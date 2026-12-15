import uuid

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import contexto_requisicao, exigir_perfil, versao_esperada
from app.api.schemas import (
    CancelamentoEntrada,
    PendenciaEntrada,
    PropostaEntrada,
    PropostaSaida,
    ReprovacaoEntrada,
    ReservaSaida,
)
from app.application import propostas, reservas
from app.application.auditoria import ContextoRequisicao
from app.application.auth import UsuarioAutenticado
from app.domain.cpf import mascarar_cpf
from app.infra.db import obter_sessao
from app.infra.modelos import AssociadoModelo, PropostaModelo

PERFIS_ANALISE = ("ANALISTA", "GERENTE")

router = APIRouter(prefix="/propostas", tags=["propostas"])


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
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_ANALISE)),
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
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_ANALISE)),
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
    entrada: CancelamentoEntrada,
    response: Response,
    usuario: UsuarioAutenticado = Depends(exigir_perfil("OPERADOR", "GERENTE")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    versao: int = Depends(versao_esperada),
    sessao: Session = Depends(obter_sessao),
):
    p = propostas.cancelar(
        sessao, usuario, contexto, proposta_id, versao, entrada.motivo
    )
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


@router.post("/{proposta_id}/reserva", response_model=ReservaSaida)
def reservar(
    proposta_id: uuid.UUID,
    usuario: UsuarioAutenticado = Depends(exigir_perfil(*PERFIS_ANALISE)),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    p, nome = reservas.reservar(sessao, usuario, contexto, proposta_id)
    return ReservaSaida(proposta_id=p.id, titular=nome, reservada_ate=p.reservada_ate)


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
