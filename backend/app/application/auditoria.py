import json
import uuid
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.calendario import FUSO_NEGOCIO
from app.infra.modelos import AuditoriaModelo, UsuarioModelo

LIMITE_PADRAO = 50


@dataclass(frozen=True)
class ContextoRequisicao:
    usuario_id: uuid.UUID | None
    ip: str | None
    request_id: str | None


def para_json(dados: dict[str, Any] | None) -> dict[str, Any] | None:
    return None if dados is None else json.loads(json.dumps(dados, default=str))


def _inicio_do_dia(dia: date) -> datetime:
    return datetime.combine(dia, time.min, tzinfo=FUSO_NEGOCIO)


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
            antes=para_json(antes),
            depois=para_json(depois),
            ip=contexto.ip,
            request_id=contexto.request_id,
        )
    )


def listar_auditoria(
    sessao: Session,
    *,
    entidade: str | None = None,
    entidade_id: str | None = None,
    acao: str | None = None,
    login: str | None = None,
    de: date | None = None,
    ate: date | None = None,
    cursor: int | None = None,
    limite: int = LIMITE_PADRAO,
) -> tuple[list[dict[str, Any]], str | None]:
    consulta = (
        select(AuditoriaModelo, UsuarioModelo.nome, UsuarioModelo.login)
        .outerjoin(UsuarioModelo, UsuarioModelo.id == AuditoriaModelo.usuario_id)
        .order_by(AuditoriaModelo.id.desc())
        .limit(limite + 1)
    )
    if entidade:
        consulta = consulta.where(AuditoriaModelo.entidade == entidade)
    if entidade_id:
        consulta = consulta.where(AuditoriaModelo.entidade_id == entidade_id)
    if acao:
        consulta = consulta.where(AuditoriaModelo.acao.icontains(acao, autoescape=True))
    if login:
        consulta = consulta.where(UsuarioModelo.login == login)
    if de:
        consulta = consulta.where(AuditoriaModelo.criado_em >= _inicio_do_dia(de))
    if ate:
        consulta = consulta.where(
            AuditoriaModelo.criado_em < _inicio_do_dia(ate + timedelta(days=1))
        )
    if cursor:
        consulta = consulta.where(AuditoriaModelo.id < cursor)

    linhas = sessao.execute(consulta).all()
    tem_mais = len(linhas) > limite
    linhas = linhas[:limite]

    itens = [
        {
            "id": a.id,
            "em": a.criado_em,
            "usuario": nome,
            "login": login_usuario,
            "acao": a.acao,
            "entidade": a.entidade,
            "entidade_id": a.entidade_id,
            "antes": a.antes,
            "depois": a.depois,
            "ip": str(a.ip) if a.ip else None,
            "request_id": a.request_id,
        }
        for a, nome, login_usuario in linhas
    ]
    proximo = str(linhas[-1][0].id) if tem_mais else None
    return itens, proximo
