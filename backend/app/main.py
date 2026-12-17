import logging
import os
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.erros import registrar_tratadores
from app.api.health import router as health_router
from app.api.rotas_admin import router as admin_router
from app.api.rotas_associados import router as associados_router
from app.api.rotas_auditoria import router as auditoria_router
from app.api.rotas_auth import router as auth_router
from app.api.rotas_contratos import router as contratos_router
from app.api.rotas_eventos import router as eventos_router
from app.api.rotas_feriados import router as feriados_router
from app.api.rotas_propostas import router as propostas_router
from app.api.rotas_simulacoes import router as simulacoes_router
from app.infra.logs import configurar_logs, query_segura

configurar_logs()
logger_http = logging.getLogger("app.http")
ROTAS_SILENCIOSAS = frozenset({"/api/v1/health/live", "/api/v1/health/ready"})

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
    inicio = time.perf_counter()

    resposta = await call_next(request)

    resposta.headers["X-Request-Id"] = request_id
    if request.url.path not in ROTAS_SILENCIOSAS:
        logger_http.info(
            "requisição",
            extra={
                "request_id": request_id,
                "metodo": request.method,
                "rota": request.url.path,
                "query": query_segura(request.query_params.multi_items()),
                "status": resposta.status_code,
                "duracao_ms": round((time.perf_counter() - inicio) * 1000, 1),
                "usuario_id": getattr(request.state, "usuario_id", None),
            },
        )
    return resposta


app.include_router(admin_router, prefix="/api/v1")
app.include_router(associados_router, prefix="/api/v1")
app.include_router(auditoria_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(contratos_router, prefix="/api/v1")
app.include_router(eventos_router, prefix="/api/v1")
app.include_router(feriados_router, prefix="/api/v1")
app.include_router(health_router, prefix="/api/v1")
app.include_router(propostas_router, prefix="/api/v1")
app.include_router(simulacoes_router, prefix="/api/v1")
