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
from app.application.simulacoes import carregar_feriados, compromissos_do_associado
from app.domain.calendario import data_liberacao as calcular_data_liberacao
from app.domain.calendario import prazo_expiracao
from app.domain.cpf import mascarar_cpf
from app.domain.dinheiro import arredondar
from app.domain.erros import ErroDominio
from app.domain.estados import APROVADA, EM_ANALISE, REPROVADA, validar_transicao
from app.domain.regras import Alcada
from app.domain.simulacao import ResultadoSimulacao, simular, validar_entrada
from app.infra.modelos import (
    AprovacaoModelo,
    AssociadoModelo,
    PropostaModelo,
    PropostaParcelaModelo,
    UsuarioModelo,
)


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
) -> tuple[PropostaModelo, AssociadoModelo]:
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
    compromissos = compromissos_do_associado(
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
    return proposta, associado


def criar_proposta(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    cpf: str,
    valor: Decimal,
    prazo: int,
    data_liberacao: date | None,
) -> tuple[PropostaModelo, AssociadoModelo]:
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
    sessao.commit()
    return proposta, associado
