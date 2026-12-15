from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import contexto_requisicao, exigir_perfil
from app.api.schemas import PropostaEntrada, PropostaSaida
from app.application import propostas
from app.application.auditoria import ContextoRequisicao
from app.application.auth import UsuarioAutenticado
from app.domain.cpf import mascarar_cpf
from app.infra.db import obter_sessao

router = APIRouter(prefix="/propostas", tags=["propostas"])


@router.post("", response_model=PropostaSaida, status_code=201)
def criar_proposta(
    entrada: PropostaEntrada,
    usuario: UsuarioAutenticado = Depends(exigir_perfil("OPERADOR")),
    contexto: ContextoRequisicao = Depends(contexto_requisicao),
    sessao: Session = Depends(obter_sessao),
):
    p, associado = propostas.criar_proposta(
        sessao,
        usuario,
        contexto,
        entrada.cpf,
        entrada.valor_solicitado,
        entrada.prazo_meses,
        entrada.data_liberacao,
    )
    return PropostaSaida(
        id=p.id,
        status=p.status,
        versao=p.versao,
        codigo_agencia=p.codigo_agencia,
        cpf=mascarar_cpf(associado.cpf),
        valor_solicitado=p.valor_solicitado,
        prazo_meses=p.prazo_meses,
        data_liberacao=p.data_liberacao,
        criado_em=p.criado_em,
    )
