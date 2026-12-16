import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from app.domain.erros import ErroDominio
from app.infra.modelos import IdempotenciaModelo

VALIDADE = timedelta(hours=24)


def _validar_chave(chave: str | None) -> uuid.UUID | None:
    if chave is None:
        return None
    try:
        return uuid.UUID(chave)
    except ValueError:
        raise ErroDominio(
            "VALIDACAO_CAMPO",
            "Idempotency-Key deve ser um UUID.",
            [{"campo": "Idempotency-Key", "valor": chave}],
        ) from None


def executar_com_idempotencia(
    sessao: Session,
    chave: str | None,
    usuario_id: uuid.UUID,
    rota: str,
    executar: Callable[[], tuple[int, Any]],
) -> tuple[int, Any]:
    chave_uuid = _validar_chave(chave)

    if chave_uuid is not None:
        sessao.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"),
            {"k": f"{chave_uuid}|{usuario_id}|{rota}"},
        )

        anterior = sessao.scalar(
            select(IdempotenciaModelo).where(
                IdempotenciaModelo.chave == chave_uuid,
                IdempotenciaModelo.usuario_id == usuario_id,
                IdempotenciaModelo.rota == rota,
                IdempotenciaModelo.criado_em > datetime.now(UTC) - VALIDADE,
            )
        )
        if anterior is not None:
            return anterior.status_http, anterior.corpo

    status, corpo = executar()

    if chave_uuid is not None:
        sessao.execute(
            delete(IdempotenciaModelo).where(
                IdempotenciaModelo.chave == chave_uuid,
                IdempotenciaModelo.usuario_id == usuario_id,
                IdempotenciaModelo.rota == rota,
            )
        )
        sessao.add(
            IdempotenciaModelo(
                chave=chave_uuid,
                usuario_id=usuario_id,
                rota=rota,
                status_http=status,
                corpo=corpo,
            )
        )

    sessao.commit()
    return status, corpo
