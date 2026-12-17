from datetime import date, datetime

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import contexto_requisicao, exigir_perfil
from app.api.schemas import DataHora, FeriadoEntrada, FeriadoSaida
from app.application import feriados, relogio
from app.application.auditoria import ContextoRequisicao
from app.application.auth import UsuarioAutenticado
from app.application.expiracao import executar_expiracao
from app.domain.calendario import FUSO_NEGOCIO
from app.domain.erros import ErroDominio
from app.infra.db import obter_sessao

router = APIRouter(prefix="/admin", tags=["admin"])


class RelogioEntrada(BaseModel):
    data_hora: datetime | None = None


class RelogioSaida(BaseModel):
    agora: DataHora
    fixado: bool


@router.get("/feriados", response_model=list[FeriadoSaida])
def listar_feriados(
    ano: int | None = Query(default=None, ge=2000, le=2100),
    _: UsuarioAutenticado = Depends(exigir_perfil("ADMIN")),
    sessao: Session = Depends(obter_sessao),
):
    return [
        FeriadoSaida(data=f.data, descricao=f.descricao)
        for f in feriados.listar(sessao, ano)
    ]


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


@router.post("/feriados", response_model=FeriadoSaida, status_code=201)
def criar_feriado(
    entrada: FeriadoEntrada,
    _: UsuarioAutenticado = Depends(exigir_perfil("ADMIN")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    f = feriados.criar(sessao, contexto, entrada.data, entrada.descricao)
    return FeriadoSaida(data=f.data, descricao=f.descricao)


@router.post("/jobs/expiracao", include_in_schema=relogio.modo_avaliacao())
def rodar_expiracao(request: Request, sessao: Session = Depends(obter_sessao)):
    if not relogio.modo_avaliacao():
        raise ErroDominio("NAO_ENCONTRADO", "Recurso não encontrado.")
    total = executar_expiracao(sessao, request.state.request_id)
    return {"expiradas": total}


@router.delete("/feriados/{data}", status_code=204)
def remover_feriado(
    data: date,
    _: UsuarioAutenticado = Depends(exigir_perfil("ADMIN")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    feriados.remover(sessao, contexto, data)
    return Response(status_code=204)
