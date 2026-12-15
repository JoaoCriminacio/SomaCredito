from dataclasses import asdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import PERFIS_PROPOSTA, exigir_perfil
from app.api.schemas import IofSaida, ParcelaSaida, SimulacaoEntrada, SimulacaoSaida
from app.application import simulacoes
from app.domain.cpf import mascarar_cpf
from app.domain.dinheiro import arredondar
from app.infra.db import obter_sessao

router = APIRouter(prefix="/simulacoes", tags=["simulacoes"])


@router.post(
    "",
    response_model=SimulacaoSaida,
    dependencies=[Depends(exigir_perfil(*PERFIS_PROPOSTA))],
)
def simular(entrada: SimulacaoEntrada, sessao: Session = Depends(obter_sessao)):
    associado, data_lib, r = simulacoes.simular_para_cpf(
        sessao,
        entrada.cpf,
        entrada.valor_solicitado,
        entrada.prazo_meses,
        entrada.data_liberacao,
    )
    return SimulacaoSaida(
        cpf=mascarar_cpf(associado.cpf),
        valor_solicitado=arredondar(entrada.valor_solicitado),
        prazo_meses=entrada.prazo_meses,
        data_liberacao=data_lib,
        score=r.score,
        faixa=r.faixa,
        taxa_mensal=r.taxa_mensal,
        valor_parcela=r.parcelas[0].valor if r.parcelas else None,
        iof=IofSaida(**asdict(r.iof)) if r.iof else None,
        valor_liquido=r.valor_liquido,
        comprometimento=r.comprometimento,
        alcada=r.alcada.value,
        motivo_reprovacao=r.motivo_reprovacao,
        parcelas=[ParcelaSaida(**asdict(p)) for p in r.parcelas],
    )
