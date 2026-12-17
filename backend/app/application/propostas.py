import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.application import relogio
from app.application.acoes import aplicar_mudanca, carregar_para_acao, retrato
from app.application.associados import buscar_por_cpf, para_dominio
from app.application.auditoria import ContextoRequisicao, registrar_auditoria
from app.application.auth import UsuarioAutenticado
from app.application.eventos import estado_para_evento, registrar_evento
from app.application.reservas import exigir_reserva, limpar_reserva
from app.application.simulacoes import carregar_feriados, compromissos_para_submissao
from app.domain.calendario import data_liberacao as calcular_data_liberacao
from app.domain.calendario import prazo_expiracao
from app.domain.cpf import mascarar_cpf
from app.domain.dinheiro import arredondar
from app.domain.erros import ErroDominio
from app.domain.estados import (
    AGUARDANDO_GERENTE,
    APROVADA,
    CANCELADA,
    EM_ANALISE,
    PENDENTE_DOCUMENTACAO,
    RASCUNHO,
    REPROVADA,
    validar_transicao,
)
from app.domain.regras import Alcada
from app.domain.simulacao import ResultadoSimulacao, simular, validar_entrada
from app.infra.modelos import (
    AprovacaoModelo,
    AssociadoModelo,
    PendenciaModelo,
    PropostaModelo,
    PropostaParcelaModelo,
    UsuarioModelo,
)

MAX_PENDENCIAS = 3
PERFIS_DECISAO = ("ANALISTA", "GERENTE")


def id_usuario_sistema(sessao: Session) -> uuid.UUID:
    return sessao.scalar(
        select(UsuarioModelo.id).where(UsuarioModelo.login == "sistema")
    )


def calcular_e_gravar(
    sessao: Session,
    proposta: PropostaModelo,
    associado: AssociadoModelo,
    hoje: date,
    feriados: set[date],
    compromissos: list[Decimal],
) -> ResultadoSimulacao:
    if proposta.data_liberacao is None or proposta.data_liberacao < hoje:
        proposta.data_liberacao = calcular_data_liberacao(hoje, feriados)

    r = simular(
        para_dominio(associado),
        proposta.valor_solicitado,
        proposta.prazo_meses,
        proposta.data_liberacao,
        hoje,
        compromissos,
    )

    proposta.score = r.score
    proposta.faixa = r.faixa
    proposta.taxa_mensal = r.taxa_mensal
    proposta.valor_parcela = r.parcelas[0].valor if r.parcelas else None
    proposta.iof_total = r.iof.total if r.iof else None
    proposta.valor_liquido = r.valor_liquido
    proposta.comprometimento = r.comprometimento
    proposta.alcada = r.alcada.value
    proposta.motivo_reprovacao = r.motivo_reprovacao

    sessao.execute(
        delete(PropostaParcelaModelo).where(
            PropostaParcelaModelo.proposta_id == proposta.id
        )
    )
    for p in r.parcelas:
        sessao.add(
            PropostaParcelaModelo(
                proposta_id=proposta.id,
                numero=p.numero,
                vencimento=p.vencimento,
                valor=p.valor,
                juros=p.juros,
                amortizacao=p.amortizacao,
                saldo=p.saldo,
            )
        )
    return r


def submeter(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    proposta_id: uuid.UUID,
    versao: int,
) -> PropostaModelo:
    proposta = carregar_para_acao(sessao, usuario, proposta_id, versao)
    validar_transicao(proposta.status, "submeter")
    if proposta.criado_por != usuario.id:
        raise ErroDominio(
            "SEM_PERMISSAO", "Somente o operador que criou a proposta pode submetê-la."
        )

    antes = retrato(proposta)

    associado = sessao.scalar(
        select(AssociadoModelo)
        .where(AssociadoModelo.id == proposta.associado_id)
        .with_for_update()
    )

    hoje, agora = relogio.hoje(sessao), relogio.agora(sessao)
    feriados = carregar_feriados(sessao)
    compromissos = compromissos_para_submissao(
        sessao, associado.id, excluir_proposta_id=proposta.id
    )

    r = calcular_e_gravar(sessao, proposta, associado, hoje, feriados, compromissos)
    proposta.submetida_em = agora

    if r.alcada == Alcada.REPROVADA:
        novo_status = REPROVADA
    elif r.alcada == Alcada.AUTOMATICA:
        novo_status = APROVADA
        sessao.add(
            AprovacaoModelo(
                proposta_id=proposta.id,
                usuario_id=id_usuario_sistema(sessao),
                etapa=1,
                criado_em=agora,
            )
        )
    else:
        novo_status = EM_ANALISE

    if novo_status != REPROVADA:
        proposta.expira_em = prazo_expiracao(hoje, feriados)

    aplicar_mudanca(
        sessao,
        contexto,
        proposta,
        acao="submeter",
        novo_status=novo_status,
        antes=antes,
    )
    sessao.commit()
    return proposta


def exigir_alcada(proposta: PropostaModelo, usuario: UsuarioAutenticado) -> None:
    if proposta.criado_por == usuario.id:
        raise ErroDominio(
            "SEGREGACAO_FUNCOES",
            "Quem criou a proposta não pode aprová-la nem reprová-la.",
        )
    if usuario.perfil not in PERFIS_DECISAO:
        raise ErroDominio(
            "ALCADA_INSUFICIENTE", "A decisão exige um analista ou um gerente."
        )
    if proposta.status == AGUARDANDO_GERENTE and usuario.perfil != "GERENTE":
        raise ErroDominio(
            "ALCADA_INSUFICIENTE", "Nesta etapa, a decisão exige um gerente."
        )


def aprovar(sessao, usuario, contexto, proposta_id, versao) -> PropostaModelo:
    proposta = carregar_para_acao(sessao, usuario, proposta_id, versao)
    validar_transicao(proposta.status, "aprovar")
    exigir_alcada(proposta, usuario)

    if proposta.status == AGUARDANDO_GERENTE:
        primeiro_aprovador = sessao.scalar(
            select(AprovacaoModelo.usuario_id).where(
                AprovacaoModelo.proposta_id == proposta.id, AprovacaoModelo.etapa == 1
            )
        )
        if primeiro_aprovador == usuario.id:
            raise ErroDominio(
                "SEGREGACAO_FUNCOES",
                "Os dois aprovadores devem ser pessoas diferentes.",
            )

    exigir_reserva(sessao, proposta, usuario)
    antes = retrato(proposta)

    if proposta.status == EM_ANALISE:
        etapa = 1
        novo_status = (
            APROVADA if proposta.alcada == Alcada.SIMPLES.value else AGUARDANDO_GERENTE
        )
    else:
        etapa = 2
        novo_status = APROVADA

    sessao.add(
        AprovacaoModelo(
            proposta_id=proposta.id,
            usuario_id=usuario.id,
            etapa=etapa,
            criado_em=relogio.agora(sessao),
        )
    )
    limpar_reserva(proposta)
    aplicar_mudanca(
        sessao,
        contexto,
        proposta,
        acao="aprovar",
        novo_status=novo_status,
        antes=antes,
        extras={"etapa": etapa},
    )
    sessao.commit()
    return proposta


def reprovar(
    sessao, usuario, contexto, proposta_id, versao, motivo: str
) -> PropostaModelo:
    proposta = carregar_para_acao(sessao, usuario, proposta_id, versao)
    validar_transicao(proposta.status, "reprovar")
    exigir_alcada(proposta, usuario)

    exigir_reserva(sessao, proposta, usuario)
    antes = retrato(proposta)
    proposta.motivo_reprovacao = motivo
    limpar_reserva(proposta)
    aplicar_mudanca(
        sessao, contexto, proposta, acao="reprovar", novo_status=REPROVADA, antes=antes
    )
    sessao.commit()
    return proposta


def pendenciar(
    sessao, usuario, contexto, proposta_id, versao, descricao: str
) -> PropostaModelo:
    proposta = carregar_para_acao(sessao, usuario, proposta_id, versao)
    validar_transicao(proposta.status, "pendenciar")
    exigir_reserva(sessao, proposta, usuario)

    hoje, agora = relogio.hoje(sessao), relogio.agora(sessao)
    antes = retrato(proposta)

    sessao.add(
        PendenciaModelo(
            proposta_id=proposta.id,
            usuario_id=usuario.id,
            descricao=descricao,
            criado_em=agora,
        )
    )
    proposta.quantidade_pendencias += 1
    proposta.expira_em = prazo_expiracao(hoje, carregar_feriados(sessao))
    limpar_reserva(proposta)
    aplicar_mudanca(
        sessao,
        contexto,
        proposta,
        acao="pendenciar",
        novo_status=PENDENTE_DOCUMENTACAO,
        antes=antes,
        extras={"descricao": descricao, "pendencia": proposta.quantidade_pendencias},
    )

    if proposta.quantidade_pendencias >= MAX_PENDENCIAS:
        antes_sistema = retrato(proposta)
        proposta.motivo_reprovacao = "PENDENCIAS_EXCEDIDAS"
        contexto_sistema = ContextoRequisicao(
            usuario_id=id_usuario_sistema(sessao),
            ip=contexto.ip,
            request_id=contexto.request_id,
        )
        aplicar_mudanca(
            sessao,
            contexto_sistema,
            proposta,
            acao="exceder_pendencias",
            novo_status=REPROVADA,
            antes=antes_sistema,
        )

    sessao.commit()
    return proposta


def reenviar(sessao, usuario, contexto, proposta_id, versao) -> PropostaModelo:
    proposta = carregar_para_acao(sessao, usuario, proposta_id, versao)
    validar_transicao(proposta.status, "reenviar")
    antes = retrato(proposta)

    associado = sessao.scalar(
        select(AssociadoModelo)
        .where(AssociadoModelo.id == proposta.associado_id)
        .with_for_update()
    )
    hoje, agora = relogio.hoje(sessao), relogio.agora(sessao)
    feriados = carregar_feriados(sessao)
    compromissos = compromissos_para_submissao(
        sessao, associado.id, excluir_proposta_id=proposta.id
    )

    sessao.execute(
        delete(AprovacaoModelo).where(AprovacaoModelo.proposta_id == proposta.id)
    )

    r = calcular_e_gravar(sessao, proposta, associado, hoje, feriados, compromissos)
    proposta.submetida_em = agora
    proposta.expira_em = prazo_expiracao(hoje, feriados)

    if r.alcada == Alcada.REPROVADA:
        novo_status = REPROVADA
    else:
        novo_status = EM_ANALISE
        if r.alcada == Alcada.AUTOMATICA:
            proposta.alcada = Alcada.SIMPLES.value

    aplicar_mudanca(
        sessao,
        contexto,
        proposta,
        acao="reenviar",
        novo_status=novo_status,
        antes=antes,
    )
    sessao.commit()
    return proposta


def cancelar(
    sessao, usuario, contexto, proposta_id, versao, motivo: str | None
) -> PropostaModelo:
    proposta = carregar_para_acao(sessao, usuario, proposta_id, versao)
    validar_transicao(proposta.status, "cancelar")

    eh_criador = proposta.criado_por == usuario.id
    if proposta.status == RASCUNHO:
        if not eh_criador:
            raise ErroDominio(
                "SEM_PERMISSAO", "Só quem criou pode cancelar um rascunho."
            )
    else:
        if not (eh_criador or usuario.perfil == "GERENTE"):
            raise ErroDominio(
                "SEM_PERMISSAO", "Só o criador ou um gerente da agência pode cancelar."
            )
        if not motivo or not motivo.strip():
            raise ErroDominio(
                "VALIDACAO_CAMPO",
                "O motivo do cancelamento é obrigatório.",
                [{"campo": "motivo", "valor": motivo}],
            )

    antes = retrato(proposta)
    limpar_reserva(proposta)
    aplicar_mudanca(
        sessao,
        contexto,
        proposta,
        acao="cancelar",
        novo_status=CANCELADA,
        antes=antes,
        extras={"motivo": motivo},
    )
    sessao.commit()
    return proposta


def criar_proposta(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    cpf: str,
    valor: Decimal,
    prazo: int,
    data_liberacao: date | None,
) -> PropostaModelo:
    associado = buscar_por_cpf(sessao, cpf, "ASSOCIADO_NAO_ENCONTRADO")
    validar_entrada(valor, prazo, data_liberacao, relogio.hoje(sessao))
    valor = arredondar(valor)

    proposta = PropostaModelo(
        id=uuid.uuid4(),
        codigo_agencia=usuario.codigo_agencia,
        associado_id=associado.id,
        criado_por=usuario.id,
        status="RASCUNHO",
        versao=1,
        valor_solicitado=valor,
        prazo_meses=prazo,
        data_liberacao=data_liberacao,
        criado_em=relogio.agora(sessao),
    )
    sessao.add(proposta)
    sessao.flush()
    registrar_auditoria(
        sessao,
        contexto,
        acao="PROPOSTA_CRIADA",
        entidade="proposta",
        entidade_id=str(proposta.id),
        depois={
            "status": "RASCUNHO",
            "cpf": mascarar_cpf(associado.cpf),
            "valor_solicitado": valor,
            "prazo_meses": prazo,
            "data_liberacao": data_liberacao,
        },
    )
    registrar_evento(
        sessao,
        codigo_agencia=proposta.codigo_agencia,
        tipo="PROPOSTA_CRIADA",
        proposta_id=proposta.id,
        payload=estado_para_evento(sessao, proposta, relogio.agora(sessao)),
    )
    sessao.commit()
    return proposta
