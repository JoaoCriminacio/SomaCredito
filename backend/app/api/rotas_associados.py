from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import PERFIS_PROPOSTA, exigir_perfil
from app.api.schemas import AssociadoSaida
from app.application import associados
from app.domain.cpf import mascarar_cpf
from app.infra.db import obter_sessao

router = APIRouter(prefix="/associados", tags=["associados"])


@router.get(
    "",
    response_model=AssociadoSaida,
    dependencies=[Depends(exigir_perfil(*PERFIS_PROPOSTA))],
)
def buscar_associado(cpf: str, sessao: Session = Depends(obter_sessao)):
    a = associados.buscar_por_cpf(sessao, cpf)
    return AssociadoSaida(
        id=a.id,
        nome=a.nome,
        cpf=mascarar_cpf(a.cpf),
        data_associacao=a.data_associacao,
        renda=a.renda,
        possui_restricao=a.possui_restricao,
    )
