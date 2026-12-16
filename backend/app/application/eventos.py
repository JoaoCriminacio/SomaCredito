import uuid
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.application.auditoria import para_json
from app.infra.db import FabricaSessao
from app.infra.modelos import EventoModelo

TRAVA_EVENTOS = 4242


def registrar_evento(
    sessao: Session,
    *,
    codigo_agencia: str,
    tipo: str,
    proposta_id: uuid.UUID | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    sessao.execute(
        text("SELECT pg_advisory_xact_lock(:chave)"), {"chave": TRAVA_EVENTOS}
    )
    sessao.add(
        EventoModelo(
            codigo_agencia=codigo_agencia,
            tipo=tipo,
            proposta_id=proposta_id,
            payload=para_json(payload or {}),
        )
    )


def buscar_eventos(
    codigo_agencia: str, depois_de_id: int, limite: int = 100
) -> list[dict[str, Any]]:
    with FabricaSessao() as sessao:
        eventos = sessao.scalars(
            select(EventoModelo)
            .where(
                EventoModelo.codigo_agencia == codigo_agencia,
                EventoModelo.id > depois_de_id,
            )
            .order_by(EventoModelo.id)
            .limit(limite)
        ).all()
        return [{"id": e.id, "tipo": e.tipo, "payload": e.payload} for e in eventos]


def ultimo_id_da_agencia(codigo_agencia: str) -> int:
    with FabricaSessao() as sessao:
        return sessao.scalar(
            select(func.coalesce(func.max(EventoModelo.id), 0)).where(
                EventoModelo.codigo_agencia == codigo_agencia
            )
        )
