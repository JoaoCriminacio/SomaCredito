from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.application.auth import UsuarioAutenticado, autenticar_token
from app.application.auditoria import ContextoRequisicao
from app.domain.erros import ErroDominio
from app.infra.db import obter_sessao

PERFIS_PROPOSTA = ("OPERADOR", "ANALISTA", "GERENTE")

esquema_bearer = HTTPBearer(auto_error=False)


def usuario_atual(
    credenciais: HTTPAuthorizationCredentials | None = Depends(esquema_bearer),
    sessao: Session = Depends(obter_sessao),
) -> UsuarioAutenticado:
    if credenciais is None:
        raise ErroDominio("NAO_AUTENTICADO", "Autenticação necessária.")
    return autenticar_token(sessao, credenciais.credentials)


def exigir_perfil(*perfis: str):
    def verificar(
        usuario: UsuarioAutenticado = Depends(usuario_atual),
    ) -> UsuarioAutenticado:
        if usuario.perfil not in perfis:
            raise ErroDominio(
                "SEM_PERMISSAO", "Seu perfil não pode executar esta ação."
            )
        return usuario

    return verificar


def contexto_requisicao(
    request: Request, usuario: UsuarioAutenticado = Depends(usuario_atual)
) -> ContextoRequisicao:
    encaminhado = request.headers.get("X-Forwarded-For")
    ip = (
        encaminhado.split(",")[0].strip()
        if encaminhado
        else (request.client.host if request.client else None)
    )
    return ContextoRequisicao(
        usuario_id=usuario.id, ip=ip, request_id=request.state.request_id
    )
