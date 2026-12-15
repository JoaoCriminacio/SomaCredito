import os
from datetime import UTC, date, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domain.calendario import FUSO_NEGOCIO
from app.infra.modelos import RelogioModelo


def modo_avaliacao() -> bool:
    return os.environ.get("APP_ENV") == "avaliacao"


def agora(sessao: Session) -> datetime:
    if modo_avaliacao():
        fixada = sessao.scalar(select(RelogioModelo.agora).where(RelogioModelo.id == 1))
        if fixada is not None:
            return fixada
    return datetime.now(UTC)


def hoje(sessao: Session) -> date:
    return agora(sessao).astimezone(FUSO_NEGOCIO).date()


def definir(sessao: Session, data_hora: datetime | None) -> None:
    sessao.execute(
        update(RelogioModelo).where(RelogioModelo.id == 1).values(agora=data_hora)
    )
