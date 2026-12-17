import uuid
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import (
    PERFIS_PROPOSTA,
    contexto_requisicao,
    exigir_perfil,
    versao_esperada,
)
from app.api.schemas import (
    CancelamentoEntrada,
    ContratoSaida,
    EventoHistorico,
    PaginaFila,
    PendenciaEntrada,
    PropostaDetalhe,
    PropostaEntrada,
    PropostaSaida,
    ReprovacaoEntrada,
    ReservaSaida,
)
from app.application import (
    consultas,
    contratos,
    idempotencia,
    propostas,
    relogio,
    reservas,
)
from app.application.auditoria import ContextoRequisicao
from app.application.auth import UsuarioAutenticado
from app.domain.cpf import mascarar_cpf
from app.infra.db import obter_sessao
from app.infra.modelos import AssociadoModelo, PropostaModelo

PERFIS_ANALISE = ("ANALISTA", "GERENTE")

router = APIRouter(prefix="/propostas", tags=["propostas"])


@router.get("", response_model=PaginaFila)
def listar(
    status: list[str] | None = Query(default=None),
    faixa: str | None = None,
    valor_min: Decimal | None = None,
    valor_max: Decimal | None = None,
    criada_de: date | None = None,
    criada_ate: date | None = None,
    cpf: str | None = None,
    ordenacao: str = "-criado_em",
    limite: int = Query(default=20, ge=1, le=100),
    cursor: str | None = None,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_PROPOSTA)),
    sessao: Session = Depends(obter_sessao),
):
    itens, proximo = consultas.listar_propostas(
        sessao,
        usuario,
        status=status,
        faixa=faixa,
        valor_min=valor_min,
        valor_max=valor_max,
        criada_de=criada_de,
        criada_ate=criada_ate,
        cpf=cpf,
        ordenacao=ordenacao,
        limite=limite,
        cursor=cursor,
    )
    return PaginaFila(itens=itens, proximo_cursor=proximo)


@router.get("/{proposta_id}", response_model=PropostaDetalhe)
def detalhar(
    proposta_id: uuid.UUID,
    response: Response,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_PROPOSTA)),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    detalhe = consultas.detalhar_proposta(sessao, usuario, contexto, proposta_id)
    response.headers["ETag"] = f'"{detalhe["versao"]}"'
    return detalhe


@router.get("/{proposta_id}/historico", response_model=list[EventoHistorico])
def historico(
    proposta_id: uuid.UUID,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_PROPOSTA)),
    sessao: Session = Depends(obter_sessao),
):
    return consultas.historico(sessao, usuario, proposta_id)


@router.post("", response_model=PropostaSaida, status_code=201)
def criar_proposta(
    entrada: PropostaEntrada,
    response: Response,
    usuario: UsuarioAutenticado = Depends(exigir_perfil("OPERADOR")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    p = propostas.criar_proposta(
        sessao,
        usuario,
        contexto,
        entrada.cpf,
        entrada.valor_solicitado,
        entrada.prazo_meses,
        entrada.data_liberacao,
    )
    return _saida(sessao, p, response)


@router.post("/{proposta_id}/aprovar", response_model=PropostaSaida)
def aprovar(
    proposta_id: uuid.UUID,
    response: Response,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_PROPOSTA)),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    versao: int = Depends(versao_esperada),
    sessao: Session = Depends(obter_sessao),
):
    p = propostas.aprovar(sessao, usuario, contexto, proposta_id, versao)
    return _saida(sessao, p, response)


@router.post("/{proposta_id}/reprovar", response_model=PropostaSaida)
def reprovar(
    proposta_id: uuid.UUID,
    entrada: ReprovacaoEntrada,
    response: Response,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_PROPOSTA)),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    versao: int = Depends(versao_esperada),
    sessao: Session = Depends(obter_sessao),
):
    p = propostas.reprovar(
        sessao, usuario, contexto, proposta_id, versao, entrada.motivo
    )
    return _saida(sessao, p, response)


@router.post("/{proposta_id}/pendenciar", response_model=PropostaSaida)
def pendenciar(
    proposta_id: uuid.UUID,
    entrada: PendenciaEntrada,
    response: Response,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_ANALISE)),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    versao: int = Depends(versao_esperada),
    sessao: Session = Depends(obter_sessao),
):
    p = propostas.pendenciar(
        sessao, usuario, contexto, proposta_id, versao, entrada.descricao
    )
    return _saida(sessao, p, response)


@router.post("/{proposta_id}/reenviar", response_model=PropostaSaida)
def reenviar(
    proposta_id: uuid.UUID,
    response: Response,
    usuario: UsuarioAutenticado = Depends(exigir_perfil("OPERADOR")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    versao: int = Depends(versao_esperada),
    sessao: Session = Depends(obter_sessao),
):
    p = propostas.reenviar(sessao, usuario, contexto, proposta_id, versao)
    return _saida(sessao, p, response)


@router.post("/{proposta_id}/cancelar", response_model=PropostaSaida)
def cancelar(
    proposta_id: uuid.UUID,
    response: Response,
    entrada: CancelamentoEntrada | None = None,
    usuario: UsuarioAutenticado = Depends(exigir_perfil("OPERADOR", "GERENTE")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    versao: int = Depends(versao_esperada),
    sessao: Session = Depends(obter_sessao),
):
    motivo = entrada.motivo if entrada else None
    p = propostas.cancelar(sessao, usuario, contexto, proposta_id, versao, motivo)
    return _saida(sessao, p, response)


@router.post("/{proposta_id}/submeter", response_model=PropostaSaida)
def submeter(
    proposta_id: uuid.UUID,
    response: Response,
    usuario: UsuarioAutenticado = Depends(exigir_perfil("OPERADOR")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    versao: int = Depends(versao_esperada),
    sessao: Session = Depends(obter_sessao),
):
    p = propostas.submeter(sessao, usuario, contexto, proposta_id, versao)
    return _saida(sessao, p, response)


@router.post("/{proposta_id}/contratar", response_model=ContratoSaida, status_code=201)
def contratar(
    proposta_id: uuid.UUID,
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    usuario: UsuarioAutenticado = Depends(exigir_perfil("OPERADOR")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    versao: int = Depends(versao_esperada),
    sessao: Session = Depends(obter_sessao),
):
    def executar():
        contrato = contratos.contratar(sessao, usuario, contexto, proposta_id, versao)
        corpo = ContratoSaida(**contratos.montar_contrato(sessao, contrato)).model_dump(
            mode="json"
        )
        return 201, corpo

    status, corpo = idempotencia.executar_com_idempotencia(
        sessao, idempotency_key, usuario.id, f"POST {request.url.path}", executar
    )
    return JSONResponse(status_code=status, content=corpo)


@router.post("/{proposta_id}/reserva", response_model=ReservaSaida)
def reservar(
    proposta_id: uuid.UUID,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_ANALISE)),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    p, nome = reservas.reservar(sessao, usuario, contexto, proposta_id)
    return ReservaSaida(
        proposta_id=p.id,
        titular=nome,
        reservada_ate=p.reservada_ate,
        agora_servidor=relogio.agora(sessao),
    )


@router.delete("/{proposta_id}/reserva", status_code=204)
def liberar_reserva(
    proposta_id: uuid.UUID,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_ANALISE)),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    reservas.liberar(sessao, usuario, contexto, proposta_id)
    return Response(status_code=204)


def _saida(sessao: Session, p: PropostaModelo, response: Response) -> PropostaSaida:
    associado = sessao.get(AssociadoModelo, p.associado_id)
    response.headers["ETag"] = f'"{p.versao}"'
    return PropostaSaida(
        id=p.id,
        status=p.status,
        versao=p.versao,
        codigo_agencia=p.codigo_agencia,
        cpf=mascarar_cpf(associado.cpf),
        valor_solicitado=p.valor_solicitado,
        prazo_meses=p.prazo_meses,
        data_liberacao=p.data_liberacao,
        score=p.score,
        faixa=p.faixa,
        taxa_mensal=p.taxa_mensal,
        valor_parcela=p.valor_parcela,
        comprometimento=p.comprometimento,
        alcada=p.alcada,
        motivo_reprovacao=p.motivo_reprovacao,
        submetida_em=p.submetida_em,
        expira_em=p.expira_em,
        criado_em=p.criado_em,
    )
