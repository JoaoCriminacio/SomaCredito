from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.cpf import cpf_valido, normalizar_cpf
from app.domain.erros import ErroDominio
from app.domain.simulacao import Associado
from app.infra.modelos import AssociadoModelo


def buscar_por_cpf(
    sessao: Session, cpf: str, codigo_se_nao_achar: str = "NAO_ENCONTRADO"
) -> AssociadoModelo:
    if not cpf_valido(cpf):
        raise ErroDominio(
            "CPF_INVALIDO", "CPF inválido.", [{"campo": "cpf", "valor": None}]
        )

    associado = sessao.scalar(
        select(AssociadoModelo).where(AssociadoModelo.cpf == normalizar_cpf(cpf))
    )
    if associado is None:
        raise ErroDominio(
            codigo_se_nao_achar,
            "Associado não encontrado.",
            [{"campo": "cpf", "valor": None}],
        )
    return associado


def para_dominio(modelo: AssociadoModelo) -> Associado:
    return Associado(
        modelo.nome,
        modelo.cpf,
        modelo.data_associacao,
        modelo.renda,
        modelo.possui_restricao,
    )
