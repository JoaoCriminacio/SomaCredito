import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.erros import ErroDominio

logger = logging.getLogger(__name__)

STATUS_POR_CODIGO = {
    "VALIDACAO_CAMPO": 422,
    "CPF_INVALIDO": 422,
    "ASSOCIADO_NAO_ENCONTRADO": 422,
    "VALOR_FORA_LIMITE": 422,
    "PRAZO_FORA_LIMITE": 422,
    "DATA_INVALIDA": 422,
    "TRANSICAO_INVALIDA": 422,
    "PROPOSTA_EXPIRADA": 422,
    "PARCELA_FORA_DE_ORDEM": 422,
    "VALOR_PAGAMENTO_DIVERGENTE": 422,
    "CONTRATO_ENCERRADO": 422,
    "NAO_AUTENTICADO": 401,
    "TOKEN_EXPIRADO": 401,
    "SEM_PERMISSAO": 403,
    "SEGREGACAO_FUNCOES": 403,
    "ALCADA_INSUFICIENTE": 403,
    "NAO_ENCONTRADO": 404,
    "CONFLITO_VERSAO": 409,
    "PROPOSTA_RESERVADA": 423,
}

CODIGO_POR_STATUS_HTTP = {
    401: "NAO_AUTENTICADO",
    403: "SEM_PERMISSAO",
    404: "NAO_ENCONTRADO",
}


def _corpo(
    request: Request, codigo: str, mensagem: str, detalhes: list | None = None
) -> dict:
    return {
        "codigo": codigo,
        "mensagem": mensagem,
        "detalhes": jsonable_encoder(detalhes or []),
        "request_id": getattr(request.state, "request_id", None),
    }


async def tratar_erro_dominio(request: Request, erro: ErroDominio) -> JSONResponse:
    status = STATUS_POR_CODIGO.get(erro.codigo, 422)
    return JSONResponse(
        status_code=status,
        content=_corpo(request, erro.codigo, erro.mensagem, erro.detalhes),
    )


async def tratar_erro_validacao(
    request: Request, erro: RequestValidationError
) -> JSONResponse:
    detalhes = [
        {"campo": str(e["loc"][-1]) if e.get("loc") else None, "valor": e.get("input")}
        for e in erro.errors()
    ]
    return JSONResponse(
        status_code=422,
        content=_corpo(
            request, "VALIDACAO_CAMPO", "Um ou mais campos são inválidos.", detalhes
        ),
    )


async def tratar_erro_http(
    request: Request, erro: StarletteHTTPException
) -> JSONResponse:
    codigo = CODIGO_POR_STATUS_HTTP.get(erro.status_code, "ERRO_HTTP")
    return JSONResponse(
        status_code=erro.status_code, content=_corpo(request, codigo, str(erro.detail))
    )


async def tratar_erro_inesperado(request: Request, erro: Exception) -> JSONResponse:
    logger.exception("erro inesperado")
    return JSONResponse(
        status_code=500,
        content=_corpo(
            request, "ERRO_INTERNO", "Erro interno. Informe o request_id ao suporte."
        ),
    )


def registrar_tratadores(app: FastAPI) -> None:
    app.add_exception_handler(ErroDominio, tratar_erro_dominio)
    app.add_exception_handler(RequestValidationError, tratar_erro_validacao)
    app.add_exception_handler(StarletteHTTPException, tratar_erro_http)
    app.add_exception_handler(Exception, tratar_erro_inesperado)
