import ipaddress

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.application.auditoria import ContextoRequisicao
from app.application.auth import UsuarioAutenticado, autenticar_token
from app.domain.erros import ErroDominio
from app.infra.db import obter_sessao

PERFIS_PROPOSTA = ("OPERADOR", "ANALISTA", "GERENTE")

esquema_bearer = HTTPBearer(auto_error=False)


def usuario_atual(
    request: Request,
    credenciais: HTTPAuthorizationCredentials | None = Depends(esquema_bearer),
    sessao: Session = Depends(obter_sessao),
) -> UsuarioAutenticado:
    if credenciais is None:
        raise ErroDominio("NAO_AUTENTICADO", "Autenticação necessária.")
    usuario = autenticar_token(sessao, credenciais.credentials)
    request.state.usuario_id = str(usuario.id)
    return usuario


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


def _ip_valido(valor: str | None) -> str | None:
    if not valor:
        return None
    try:
        return str(ipaddress.ip_address(valor))
    except ValueError:
        return None


def contexto_requisicao(
    request: Request, usuario: UsuarioAutenticado = Depends(usuario_atual)
) -> ContextoRequisicao:
    encaminhado = request.headers.get("X-Forwarded-For")
    bruto = (
        encaminhado.split(",")[0].strip()
        if encaminhado
        else (request.client.host if request.client else None)
    )
    return ContextoRequisicao(
        usuario_id=usuario.id, ip=_ip_valido(bruto), request_id=request.state.request_id
    )


def versao_esperada(
    if_match: str | None = Header(default=None, alias="If-Match"),
) -> int:
    if if_match is None:
        raise ErroDominio(
            "VALIDACAO_CAMPO",
            "O cabeçalho If-Match é obrigatório.",
            [{"campo": "If-Match", "valor": None}],
        )
    valor = if_match.strip().removeprefix("W/").strip('"')
    if not valor.isdigit():
        raise ErroDominio(
            "VALIDACAO_CAMPO",
            "O If-Match deve conter a versão da proposta.",
            [{"campo": "If-Match", "valor": if_match}],
        )
    return int(valor)
