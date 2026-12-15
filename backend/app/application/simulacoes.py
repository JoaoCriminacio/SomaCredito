import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application import relogio
from app.application.associados import buscar_por_cpf, para_dominio
from app.domain.calendario import data_liberacao as calcular_data_liberacao
from app.domain.simulacao import ResultadoSimulacao, simular
from app.infra.modelos import AssociadoModelo, FeriadoModelo


def carregar_feriados(sessao: Session) -> set[date]:
    return set(sessao.scalars(select(FeriadoModelo.data)).all())


def parcelas_de_contratos_ativos(
    sessao: Session, associado_id: uuid.UUID
) -> list[Decimal]:
    return []


def simular_para_cpf(
    sessao: Session, cpf: str, valor: Decimal, prazo: int, data_liberacao: date | None
) -> tuple[AssociadoModelo, date, ResultadoSimulacao]:
    associado = buscar_por_cpf(sessao, cpf, "ASSOCIADO_NAO_ENCONTRADO")
    hoje = relogio.hoje(sessao)
    data_lib = data_liberacao or calcular_data_liberacao(
        hoje, carregar_feriados(sessao)
    )
    resultado = simular(
        para_dominio(associado),
        valor,
        prazo,
        data_lib,
        hoje,
        parcelas_de_contratos_ativos(sessao, associado.id),
    )
    return associado, data_lib, resultado
