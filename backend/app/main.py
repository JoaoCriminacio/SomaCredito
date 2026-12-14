from fastapi import FastAPI
from app.api.health import router as health_router
from app.api.rotas_auth import router as auth_router

app = FastAPI(
    title="Soma Crédito",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
