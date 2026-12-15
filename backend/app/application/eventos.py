import uuid
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.application.auditoria import para_json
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
