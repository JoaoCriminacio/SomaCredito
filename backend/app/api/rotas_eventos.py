import asyncio
import json
import time

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials

from app.api.deps import PERFIS_PROPOSTA, esquema_bearer
from app.application.auth import UsuarioAutenticado, autenticar_token
from app.application.eventos import buscar_eventos, ultimo_id_da_agencia
from app.domain.erros import ErroDominio
from app.infra.db import FabricaSessao

INTERVALO_CONSULTA = 0.5
PING_A_CADA = 15

router = APIRouter(prefix="/eventos", tags=["eventos"])


def _autenticar(token: str) -> UsuarioAutenticado:
    with FabricaSessao() as sessao:
        return autenticar_token(sessao, token)


def _formatar(evento: dict) -> str:
    dados = json.dumps(
        {
            "tipo": evento["tipo"],
            "proposta_id": evento["proposta_id"],
            **evento["payload"],
        },
        default=str,
    )
    return f"id: {evento['id']}\ndata: {dados}\n\n"


@router.get("")
async def eventos(
    request: Request,
    credenciais: HTTPAuthorizationCredentials | None = Depends(esquema_bearer),
    token_url: str | None = Query(
        default=None,
        alias="token",
        description="access token, para o EventSource do navegador, que não envia "
        "cabeçalhos; os demais clientes usam Authorization",
    ),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    ultimo_id_url: int | None = Query(
        default=None,
        alias="last_event_id",
        ge=0,
        description="último id recebido, para quando o front abre uma conexão nova",
    ),
):
    token = credenciais.credentials if credenciais else token_url
    if not token:
        raise ErroDominio("NAO_AUTENTICADO", "Autenticação necessária.")
    usuario = await asyncio.to_thread(_autenticar, token)
    if usuario.perfil not in PERFIS_PROPOSTA:
        raise ErroDominio("SEM_PERMISSAO", "Seu perfil não acompanha a fila.")

    if last_event_id and last_event_id.isdigit():
        inicio = int(last_event_id)
    elif ultimo_id_url is not None:
        inicio = ultimo_id_url
    else:
        inicio = await asyncio.to_thread(ultimo_id_da_agencia, usuario.codigo_agencia)

    async def gerar():
        ultimo_id = inicio
        ultimo_envio = time.monotonic()
        yield "retry: 3000\n\n"

        while not await request.is_disconnected():
            novos = await asyncio.to_thread(
                buscar_eventos, usuario.codigo_agencia, ultimo_id
            )
            for evento in novos:
                yield _formatar(evento)
                ultimo_id = evento["id"]

            agora = time.monotonic()
            if novos:
                ultimo_envio = agora
            elif agora - ultimo_envio >= PING_A_CADA:
                yield ": ping\n\n"
                ultimo_envio = agora

            await asyncio.sleep(INTERVALO_CONSULTA)

    return StreamingResponse(
        gerar(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
