import uuid

from fastapi import FastAPI, Request

from app.api.erros import registrar_tratadores
from app.api.health import router as health_router
from app.api.rotas_auth import router as auth_router
from app.api.rotas_admin import router as admin_router

app = FastAPI(
    title="Soma Crédito",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

registrar_tratadores(app)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = (request.headers.get("X-Request-Id") or str(uuid.uuid4()))[:100]
    request.state.request_id = request_id
    resposta = await call_next(request)
    resposta.headers["X-Request-Id"] = request_id
    return resposta


app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
