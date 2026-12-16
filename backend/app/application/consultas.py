import base64
import json
import uuid
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session, aliased

from app.application import relogio
from app.application.auditoria import ContextoRequisicao, registrar_auditoria
from app.application.auth import UsuarioAutenticado
from app.application.reservas import reserva_ativa
from app.domain.calendario import FUSO_NEGOCIO
from app.domain.cpf import cpf_valido, formatar_cpf, mascarar_cpf, normalizar_cpf
from app.domain.erros import ErroDominio
from app.domain.estados import TODOS_OS_STATUS
from app.infra.modelos import (
    AprovacaoModelo,
    AssociadoModelo,
    AuditoriaModelo,
    ContratoModelo,
    PendenciaModelo,
    PropostaModelo,
    PropostaParcelaModelo,
    UsuarioModelo,
)

ORDENACOES = {
    "-criado_em": ("criado_em", True),
    "criado_em": ("criado_em", False),
    "-valor": ("valor_solicitado", True),
    "valor": ("valor_solicitado", False),
}
LIMITE_MAXIMO = 100
SEM_FAIXA = "SEM_FAIXA"


def _erro_campo(campo: str, valor: Any, mensagem: str) -> ErroDominio:
    return ErroDominio("VALIDACAO_CAMPO", mensagem, [{"campo": campo, "valor": valor}])


def _codificar_cursor(ordenacao: str, chave: Any, id_: uuid.UUID) -> str:
    bruto = json.dumps([ordenacao, str(chave), str(id_)])
    return base64.urlsafe_b64encode(bruto.encode()).decode()


def _decodificar_cursor(cursor: str, ordenacao: str) -> tuple[Any, uuid.UUID]:
    try:
        ordem, chave, id_ = json.loads(base64.urlsafe_b64decode(cursor.encode()))
        if ordem != ordenacao:
            raise ValueError
        coluna, _ = ORDENACOES[ordenacao]
        valor = (
            datetime.fromisoformat(chave) if coluna == "criado_em" else Decimal(chave)
        )
        return valor, uuid.UUID(id_)
    except (ValueError, TypeError, KeyError, InvalidOperation):
        raise _erro_campo("cursor", cursor, "Cursor inválido.") from None


def _inicio_do_dia(d: date) -> datetime:
    return datetime.combine(d, time.min, tzinfo=FUSO_NEGOCIO)


def listar_propostas(
    sessao: Session,
    usuario: UsuarioAutenticado,
    *,
    status: list[str] | None = None,
    faixa: str | None = None,
    valor_min: Decimal | None = None,
    valor_max: Decimal | None = None,
    criada_de: date | None = None,
    criada_ate: date | None = None,
    cpf: str | None = None,
    ordenacao: str = "-criado_em",
    limite: int = 20,
    cursor: str | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    if ordenacao not in ORDENACOES:
        raise _erro_campo(
            "ordenacao", ordenacao, f"Use um de: {', '.join(ORDENACOES)}."
        )
    limite = max(1, min(limite, LIMITE_MAXIMO))
    nome_coluna, decrescente = ORDENACOES[ordenacao]
    coluna = getattr(PropostaModelo, nome_coluna)

    Titular = aliased(UsuarioModelo)
    consulta = (
        select(PropostaModelo, AssociadoModelo.nome, AssociadoModelo.cpf, Titular.nome)
        .join(AssociadoModelo, AssociadoModelo.id == PropostaModelo.associado_id)
        .outerjoin(Titular, Titular.id == PropostaModelo.reservada_por)
        .where(PropostaModelo.codigo_agencia == usuario.codigo_agencia)
    )

    if status:
        invalidos = set(status) - TODOS_OS_STATUS
        if invalidos:
            raise _erro_campo("status", sorted(invalidos), "Status inválido.")
        consulta = consulta.where(PropostaModelo.status.in_(status))
    if faixa == SEM_FAIXA:
        consulta = consulta.where(PropostaModelo.faixa.is_(None))
    elif faixa:
        consulta = consulta.where(PropostaModelo.faixa == faixa)
    if valor_min is not None:
        consulta = consulta.where(PropostaModelo.valor_solicitado >= valor_min)
    if valor_max is not None:
        consulta = consulta.where(PropostaModelo.valor_solicitado <= valor_max)
    if criada_de:
        consulta = consulta.where(PropostaModelo.criado_em >= _inicio_do_dia(criada_de))
    if criada_ate:
        consulta = consulta.where(
            PropostaModelo.criado_em < _inicio_do_dia(criada_ate + timedelta(days=1))
        )
    if cpf:
        if not cpf_valido(cpf):
            raise ErroDominio(
                "CPF_INVALIDO", "CPF inválido.", [{"campo": "cpf", "valor": None}]
            )
        consulta = consulta.where(AssociadoModelo.cpf == normalizar_cpf(cpf))

    if cursor:
        chave, id_ = _decodificar_cursor(cursor, ordenacao)
        posicao = tuple_(coluna, PropostaModelo.id)
        consulta = consulta.where(
            posicao < tuple_(chave, id_)
            if decrescente
            else posicao > tuple_(chave, id_)
        )

    ordem = (
        (coluna.desc(), PropostaModelo.id.desc())
        if decrescente
        else (coluna.asc(), PropostaModelo.id.asc())
    )
    linhas = sessao.execute(consulta.order_by(*ordem).limit(limite + 1)).all()

    tem_proxima = len(linhas) > limite
    linhas = linhas[:limite]
    agora = relogio.agora(sessao)

    itens = [
        {
            "id": p.id,
            "status": p.status,
            "versao": p.versao,
            "cpf": mascarar_cpf(cpf_assoc),
            "associado_nome": nome_assoc,
            "valor_solicitado": p.valor_solicitado,
            "prazo_meses": p.prazo_meses,
            "faixa": p.faixa,
            "alcada": p.alcada,
            "criado_em": p.criado_em,
            "expira_em": p.expira_em,
            "reserva": {"titular": nome_titular, "ate": p.reservada_ate}
            if reserva_ativa(p, agora)
            else None,
        }
        for p, nome_assoc, cpf_assoc, nome_titular in linhas
    ]

    proximo = None
    if tem_proxima:
        ultima = linhas[-1][0]
        proximo = _codificar_cursor(ordenacao, getattr(ultima, nome_coluna), ultima.id)
    return itens, proximo


def _carregar_da_agencia(
    sessao: Session, usuario: UsuarioAutenticado, proposta_id: uuid.UUID
) -> PropostaModelo:
    p = sessao.get(PropostaModelo, proposta_id)
    if p is None or p.codigo_agencia != usuario.codigo_agencia:
        raise ErroDominio("NAO_ENCONTRADO", "Proposta não encontrada.")
    return p


def detalhar_proposta(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    proposta_id: uuid.UUID,
) -> dict[str, Any]:
    p = _carregar_da_agencia(sessao, usuario, proposta_id)
    associado = sessao.get(AssociadoModelo, p.associado_id)

    parcelas = sessao.scalars(
        select(PropostaParcelaModelo)
        .where(PropostaParcelaModelo.proposta_id == p.id)
        .order_by(PropostaParcelaModelo.numero)
    ).all()
    aprovacoes = sessao.execute(
        select(AprovacaoModelo.etapa, UsuarioModelo.nome, AprovacaoModelo.criado_em)
        .join(UsuarioModelo, UsuarioModelo.id == AprovacaoModelo.usuario_id)
        .where(AprovacaoModelo.proposta_id == p.id)
        .order_by(AprovacaoModelo.etapa)
    ).all()
    pendencias = sessao.execute(
        select(PendenciaModelo.descricao, UsuarioModelo.nome, PendenciaModelo.criado_em)
        .join(UsuarioModelo, UsuarioModelo.id == PendenciaModelo.usuario_id)
        .where(PendenciaModelo.proposta_id == p.id)
        .order_by(PendenciaModelo.criado_em)
    ).all()

    agora = relogio.agora(sessao)
    titular = (
        sessao.scalar(
            select(UsuarioModelo.nome).where(UsuarioModelo.id == p.reservada_por)
        )
        if reserva_ativa(p, agora)
        else None
    )

    contrato_id = sessao.scalar(
        select(ContratoModelo.id).where(ContratoModelo.proposta_id == p.id)
    )

    registrar_auditoria(
        sessao,
        contexto,
        acao="CPF_VISUALIZADO",
        entidade="proposta",
        entidade_id=str(p.id),
    )
    sessao.commit()

    return {
        "id": p.id,
        "status": p.status,
        "versao": p.versao,
        "codigo_agencia": p.codigo_agencia,
        "cpf": formatar_cpf(associado.cpf),
        "associado_nome": associado.nome,
        "valor_solicitado": p.valor_solicitado,
        "prazo_meses": p.prazo_meses,
        "data_liberacao": p.data_liberacao,
        "score": p.score,
        "faixa": p.faixa,
        "taxa_mensal": p.taxa_mensal,
        "valor_parcela": p.valor_parcela,
        "iof_total": p.iof_total,
        "valor_liquido": p.valor_liquido,
        "comprometimento": p.comprometimento,
        "alcada": p.alcada,
        "motivo_reprovacao": p.motivo_reprovacao,
        "quantidade_pendencias": p.quantidade_pendencias,
        "submetida_em": p.submetida_em,
        "expira_em": p.expira_em,
        "criado_em": p.criado_em,
        "parcelas": [
            {
                "numero": x.numero,
                "vencimento": x.vencimento,
                "valor": x.valor,
                "juros": x.juros,
                "amortizacao": x.amortizacao,
                "saldo": x.saldo,
            }
            for x in parcelas
        ],
        "aprovacoes": [{"etapa": e, "usuario": n, "em": em} for e, n, em in aprovacoes],
        "pendencias": [
            {"descricao": d, "usuario": n, "em": em} for d, n, em in pendencias
        ],
        "reserva": {"titular": titular, "ate": p.reservada_ate} if titular else None,
        "contrato_id": contrato_id,
        "agora_servidor": agora,
        "criado_por_mim": p.criado_por == usuario.id,
        "reservada_por_mim": titular is not None and p.reservada_por == usuario.id,
    }


def historico(
    sessao: Session, usuario: UsuarioAutenticado, proposta_id: uuid.UUID
) -> list[dict[str, Any]]:
    _carregar_da_agencia(sessao, usuario, proposta_id)
    linhas = sessao.execute(
        select(AuditoriaModelo, UsuarioModelo.nome)
        .outerjoin(UsuarioModelo, UsuarioModelo.id == AuditoriaModelo.usuario_id)
        .where(
            AuditoriaModelo.entidade == "proposta",
            AuditoriaModelo.entidade_id == str(proposta_id),
            AuditoriaModelo.acao != "CPF_VISUALIZADO",
        )
        .order_by(AuditoriaModelo.id)
    ).all()
    return [
        {
            "id": a.id,
            "acao": a.acao,
            "usuario": nome,
            "em": a.criado_em,
            "antes": a.antes,
            "depois": a.depois,
        }
        for a, nome in linhas
    ]
