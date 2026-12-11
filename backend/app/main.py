from fastapi import FastAPI
from app.api.health import router as health_router

app = FastAPI(
    title="Soma Crédito",
    docs_url="/api/docs",              # o teste exige o OpenAPI nesse caminho
    openapi_url="/api/openapi.json",
)

app.include_router(health_router, prefix="/api/v1")
