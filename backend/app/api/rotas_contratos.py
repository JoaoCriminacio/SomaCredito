import uuid
from datetime import date

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import PERFIS_PROPOSTA, contexto_requisicao, exigir_perfil
from app.api.schemas import ContratoSaida, LiquidacaoSaida, PagamentoEntrada
from app.application import contratos, idempotencia
from app.application.auditoria import ContextoRequisicao
from app.application.auth import UsuarioAutenticado
from app.infra.db import obter_sessao

router = APIRouter(prefix="/contratos", tags=["contratos"])


@router.get("/{contrato_id}", response_model=ContratoSaida)
def obter(
    contrato_id: uuid.UUID,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_PROPOSTA)),
    sessao: Session = Depends(obter_sessao),
):
    return contratos.obter_contrato(sessao, usuario, contrato_id)


@router.get("/{contrato_id}/liquidacao", response_model=LiquidacaoSaida)
def simular_liquidacao(
    contrato_id: uuid.UUID,
    data: date = Query(..., description="AAAA-MM-DD"),
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_PROPOSTA)),
    sessao: Session = Depends(obter_sessao),
):
    return contratos.simular_liquidacao(sessao, usuario, contrato_id, data)


@router.post(
    "/{contrato_id}/parcelas/{numero}/pagamentos",
    response_model=ContratoSaida,
    status_code=201,
)
def pagar(
    contrato_id: uuid.UUID,
    numero: int,
    entrada: PagamentoEntrada,
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    usuario: UsuarioAutenticado = Depends(exigir_perfil("OPERADOR")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    def executar():
        contrato = contratos.registrar_pagamento(
            sessao, usuario, contexto, contrato_id, numero, entrada.valor
        )
        return 201, ContratoSaida(
            **contratos.montar_contrato(sessao, contrato)
        ).model_dump(mode="json")

    status, corpo = idempotencia.executar_com_idempotencia(
        sessao, idempotency_key, usuario.id, f"POST {request.url.path}", executar
    )
    return JSONResponse(status_code=status, content=corpo)


@router.post("/{contrato_id}/liquidacao", response_model=ContratoSaida)
def liquidar(
    contrato_id: uuid.UUID,
    usuario: UsuarioAutenticado = Depends(exigir_perfil("OPERADOR")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    contrato = contratos.liquidar(sessao, usuario, contexto, contrato_id)
    return contratos.montar_contrato(sessao, contrato)
