import json
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.infra.modelos import AuditoriaModelo


@dataclass(frozen=True)
class ContextoRequisicao:
    usuario_id: uuid.UUID | None
    ip: str | None
    request_id: str | None


def _para_json(dados: dict[str, Any] | None) -> dict[str, Any] | None:
    return None if dados is None else json.loads(json.dumps(dados, default=str))


def registrar_auditoria(
    sessao: Session,
    contexto: ContextoRequisicao,
    *,
    acao: str,
    entidade: str,
    entidade_id: str | None = None,
    antes: dict[str, Any] | None = None,
    depois: dict[str, Any] | None = None,
) -> None:
    sessao.add(
        AuditoriaModelo(
            usuario_id=contexto.usuario_id,
            acao=acao,
            entidade=entidade,
            entidade_id=entidade_id,
            antes=_para_json(antes),
            depois=_para_json(depois),
            ip=contexto.ip,
            request_id=contexto.request_id,
        )
    )
