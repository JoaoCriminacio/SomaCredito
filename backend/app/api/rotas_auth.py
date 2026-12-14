from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import usuario_atual
from app.api.schemas import LoginEntrada, RefreshEntrada, TokensSaida
from app.application import auth
from app.application.auth import UsuarioAutenticado
from app.infra.db import obter_sessao

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokensSaida)
def rota_login(entrada: LoginEntrada, sessao: Session = Depends(obter_sessao)):
    tokens = auth.login(sessao, entrada.login, entrada.senha)
    return TokensSaida(
        access_token=tokens.access_token, refresh_token=tokens.refresh_token
    )


@router.post("/refresh", response_model=TokensSaida)
def rota_refresh(entrada: RefreshEntrada, sessao: Session = Depends(obter_sessao)):
    tokens = auth.renovar(sessao, entrada.refresh_token)
    return TokensSaida(
        access_token=tokens.access_token, refresh_token=tokens.refresh_token
    )


@router.post("/logout", status_code=204)
def rota_logout(
    usuario: UsuarioAutenticado = Depends(usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    auth.logout(sessao, usuario)
    return Response(status_code=204)
