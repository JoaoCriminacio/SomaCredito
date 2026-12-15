from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.infra.db import obter_sessao

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live")
def live():
    return {"status": "ok"}


@router.get("/ready")
def ready(sessao: Session = Depends(obter_sessao)):
    try:
        sessao.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=503, content={"status": "indisponivel", "banco": "erro"}
        )
    return {"status": "ok", "banco": "ok"}
