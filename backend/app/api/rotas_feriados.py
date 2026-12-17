from datetime import date

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import contexto_requisicao, exigir_perfil, usuario_atual
from app.api.schemas import FeriadoEntrada, FeriadoSaida
from app.application import feriados
from app.application.auditoria import ContextoRequisicao
from app.application.auth import UsuarioAutenticado
from app.infra.db import obter_sessao

router = APIRouter(prefix="/feriados", tags=["feriados"])


@router.get("", response_model=list[FeriadoSaida])
def listar_feriados(
    ano: int | None = Query(default=None, ge=2000, le=2100),
    _: UsuarioAutenticado = Depends(usuario_atual),
    sessao: Session = Depends(obter_sessao),
):
    return [
        FeriadoSaida(data=f.data, descricao=f.descricao)
        for f in feriados.listar(sessao, ano)
    ]


@router.post("", response_model=FeriadoSaida, status_code=201)
def criar_feriado(
    entrada: FeriadoEntrada,
    _: UsuarioAutenticado = Depends(exigir_perfil("ADMIN")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    f = feriados.criar(sessao, contexto, entrada.data, entrada.descricao)
    return FeriadoSaida(data=f.data, descricao=f.descricao)


@router.delete("/{data}", status_code=204)
def remover_feriado(
    data: date,
    _: UsuarioAutenticado = Depends(exigir_perfil("ADMIN")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    feriados.remover(sessao, contexto, data)
    return Response(status_code=204)
