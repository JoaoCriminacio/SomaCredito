import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application import relogio
from app.application.auditoria import ContextoRequisicao, registrar_auditoria
from app.application.auth import UsuarioAutenticado
from app.application.eventos import registrar_evento
from app.domain.erros import ErroDominio
from app.domain.estados import ESTADOS_QUE_EXPIRAM, EXPIRADA, garantir_destino
from app.infra.modelos import PropostaModelo

CAMPOS_RETRATO = (
    "status",
    "versao",
    "score",
    "faixa",
    "taxa_mensal",
    "valor_parcela",
    "comprometimento",
    "alcada",
    "motivo_reprovacao",
    "quantidade_pendencias",
    "submetida_em",
    "expira_em",
    "reservada_por",
    "reservada_ate",
)


def retrato(proposta: PropostaModelo) -> dict[str, Any]:
    return {campo: getattr(proposta, campo) for campo in CAMPOS_RETRATO}


def esta_expirada(proposta: PropostaModelo, agora: datetime) -> bool:
    if proposta.status == EXPIRADA:
        return True
    return (
        proposta.status in ESTADOS_QUE_EXPIRAM
        and proposta.expira_em is not None
        and proposta.expira_em < agora
    )


def carregar_para_acao(
    sessao: Session,
    usuario: UsuarioAutenticado,
    proposta_id: uuid.UUID,
    versao_esperada: int | None,
) -> PropostaModelo:
    proposta = sessao.scalar(
        select(PropostaModelo).where(PropostaModelo.id == proposta_id).with_for_update()
    )

    if proposta is None or proposta.codigo_agencia != usuario.codigo_agencia:
        raise ErroDominio("NAO_ENCONTRADO", "Proposta não encontrada.")

    if esta_expirada(proposta, relogio.agora(sessao)):
        raise ErroDominio(
            "PROPOSTA_EXPIRADA",
            "O prazo desta proposta expirou.",
            [{"campo": "expira_em", "valor": proposta.expira_em}],
        )

    if versao_esperada is not None and versao_esperada != proposta.versao:
        raise ErroDominio(
            "CONFLITO_VERSAO",
            "A proposta foi alterada por outra pessoa. Recarregue e tente de novo.",
            [{"campo": "versao", "valor": proposta.versao}],
        )

    return proposta


def aplicar_mudanca(
    sessao: Session,
    contexto: ContextoRequisicao,
    proposta: PropostaModelo,
    *,
    acao: str,
    novo_status: str,
    antes: dict[str, Any],
    extras: dict[str, Any] | None = None,
) -> None:
    garantir_destino(proposta.status, acao, novo_status)

    proposta.status = novo_status
    proposta.versao += 1

    registrar_auditoria(
        sessao,
        contexto,
        acao=f"PROPOSTA_{acao.upper()}",
        entidade="proposta",
        entidade_id=str(proposta.id),
        antes=antes,
        depois=retrato(proposta) | (extras or {}),
    )
    registrar_evento(
        sessao,
        codigo_agencia=proposta.codigo_agencia,
        tipo="PROPOSTA_ATUALIZADA",
        proposta_id=proposta.id,
        payload={
            "id": proposta.id,
            "status": novo_status,
            "versao": proposta.versao,
            "acao": acao,
        },
    )
