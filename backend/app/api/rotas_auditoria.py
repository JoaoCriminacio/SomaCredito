from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import exigir_perfil
from app.api.schemas import PaginaAuditoria
from app.application.auditoria import listar_auditoria
from app.application.auth import UsuarioAutenticado
from app.domain.erros import ErroDominio
from app.infra.db import obter_sessao

router = APIRouter(prefix="/auditoria", tags=["auditoria"])


@router.get("", response_model=PaginaAuditoria)
def consultar_auditoria(
    entidade: str | None = Query(default=None, max_length=30),
    entidade_id: str | None = Query(default=None, max_length=100),
    acao: str | None = Query(default=None, max_length=50),
    usuario: str | None = Query(default=None, max_length=100, description="login"),
    de: date | None = Query(default=None),
    ate: date | None = Query(default=None),
    cursor: int | None = Query(default=None, ge=1),
    limite: int = Query(default=50, ge=1, le=100),
    _: UsuarioAutenticado = Depends(exigir_perfil("ADMIN")),
    sessao: Session = Depends(obter_sessao),
):
    if de and ate and de > ate:
        raise ErroDominio(
            "VALIDACAO_CAMPO",
            "A data inicial não pode ser depois da final.",
            [{"campo": "de", "valor": de.isoformat()}],
        )
    itens, proximo = listar_auditoria(
        sessao,
        entidade=entidade,
        entidade_id=entidade_id,
        acao=acao,
        login=usuario,
        de=de,
        ate=ate,
        cursor=cursor,
        limite=limite,
    )
    return PaginaAuditoria(itens=itens, proximo_cursor=proximo)
