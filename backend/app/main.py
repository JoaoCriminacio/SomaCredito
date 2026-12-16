import os
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.erros import registrar_tratadores
from app.api.health import router as health_router
from app.api.rotas_admin import router as admin_router
from app.api.rotas_associados import router as associados_router
from app.api.rotas_auth import router as auth_router
from app.api.rotas_contratos import router as contratos_router
from app.api.rotas_eventos import router as eventos_router
from app.api.rotas_propostas import router as propostas_router
from app.api.rotas_simulacoes import router as simulacoes_router

app = FastAPI(
    title="Soma Crédito",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

origens = [
    o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()
]
if origens:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origens,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "If-Match",
            "Idempotency-Key",
            "Last-Event-ID",
        ],
        expose_headers=["ETag", "X-Request-Id"],
    )

registrar_tratadores(app)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = (request.headers.get("X-Request-Id") or str(uuid.uuid4()))[:100]
    request.state.request_id = request_id
    resposta = await call_next(request)
    resposta.headers["X-Request-Id"] = request_id
    return resposta


app.include_router(admin_router, prefix="/api/v1")
app.include_router(associados_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(contratos_router, prefix="/api/v1")
app.include_router(eventos_router, prefix="/api/v1")
app.include_router(health_router, prefix="/api/v1")
app.include_router(propostas_router, prefix="/api/v1")
app.include_router(simulacoes_router, prefix="/api/v1")
