import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import PERFIS_PROPOSTA, exigir_perfil
from app.api.schemas import ContratoSaida
from app.application import contratos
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
