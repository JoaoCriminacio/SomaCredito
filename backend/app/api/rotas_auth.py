from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import usuario_atual
from app.api.schemas import LoginEntrada, RefreshEntrada, TokensSaida, UsuarioSessao
from app.application import auth
from app.application.auth import Tokens, UsuarioAutenticado
from app.infra.db import obter_sessao

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokensSaida)
def rota_login(entrada: LoginEntrada, sessao: Session = Depends(obter_sessao)):
    return _saida(auth.login(sessao, entrada.login, entrada.senha))


@router.post("/refresh", response_model=TokensSaida)
def rota_refresh(entrada: RefreshEntrada, sessao: Session = Depends(obter_sessao)):
    return _saida(auth.renovar(sessao, entrada.refresh_token))


@router.post("/logout", status_code=204)
def rota_logout(
    usuario: UsuarioAutenticado = Depends(usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    auth.logout(sessao, usuario)
    return Response(status_code=204)


def _saida(tokens: Tokens) -> TokensSaida:
    return TokensSaida(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
        expires_in=int(auth.DURACAO_ACCESS.total_seconds()),
        usuario=UsuarioSessao(
            nome=tokens.usuario.nome,
            perfil=tokens.usuario.perfil,
            codigo_agencia=tokens.usuario.codigo_agencia,
        ),
    )
