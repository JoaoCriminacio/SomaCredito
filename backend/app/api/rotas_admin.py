from datetime import datetime

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.api.schemas import DataHora
from app.application import relogio
from app.application.expiracao import executar_expiracao
from app.domain.calendario import FUSO_NEGOCIO
from app.domain.erros import ErroDominio
from app.infra.db import obter_sessao

router = APIRouter(prefix="/admin", tags=["admin"])


class RelogioEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    data_hora: datetime | None = None


class RelogioSaida(BaseModel):
    agora: DataHora
    fixado: bool


@router.put(
    "/relogio", response_model=RelogioSaida, include_in_schema=relogio.modo_avaliacao()
)
def definir_relogio(entrada: RelogioEntrada, sessao: Session = Depends(obter_sessao)):
    if not relogio.modo_avaliacao():
        raise ErroDominio("NAO_ENCONTRADO", "Recurso não encontrado.")

    data_hora = entrada.data_hora
    if data_hora is not None and data_hora.tzinfo is None:
        data_hora = data_hora.replace(tzinfo=FUSO_NEGOCIO)

    relogio.definir(sessao, data_hora)
    sessao.commit()
    return RelogioSaida(agora=relogio.agora(sessao), fixado=data_hora is not None)


@router.post("/jobs/expiracao", include_in_schema=relogio.modo_avaliacao())
def rodar_expiracao(request: Request, sessao: Session = Depends(obter_sessao)):
    if not relogio.modo_avaliacao():
        raise ErroDominio("NAO_ENCONTRADO", "Recurso não encontrado.")
    total = executar_expiracao(sessao, request.state.request_id)
    return {"expiradas": total}
