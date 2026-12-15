import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application import relogio
from app.application.associados import buscar_por_cpf, para_dominio
from app.domain.calendario import data_liberacao as calcular_data_liberacao
from app.domain.estados import (
    AGUARDANDO_GERENTE,
    APROVADA,
    EM_ANALISE,
    PENDENTE_DOCUMENTACAO,
)
from app.domain.simulacao import ResultadoSimulacao, simular
from app.infra.modelos import (
    AssociadoModelo,
    ContratoModelo,
    FeriadoModelo,
    PropostaModelo,
)

EM_ANDAMENTO = (EM_ANALISE, AGUARDANDO_GERENTE, PENDENTE_DOCUMENTACAO, APROVADA)


def carregar_feriados(sessao: Session) -> set[date]:
    return set(sessao.scalars(select(FeriadoModelo.data)).all())


def compromissos_do_associado(
    sessao: Session,
    associado_id: uuid.UUID,
    excluir_proposta_id: uuid.UUID | None = None,
) -> list[Decimal]:
    contratos = sessao.scalars(
        select(ContratoModelo.valor_parcela).where(
            ContratoModelo.associado_id == associado_id,
            ContratoModelo.status == "ATIVO",
        )
    ).all()

    consulta = select(PropostaModelo.valor_parcela).where(
        PropostaModelo.associado_id == associado_id,
        PropostaModelo.status.in_(EM_ANDAMENTO),
        PropostaModelo.valor_parcela.is_not(None),
    )
    if excluir_proposta_id is not None:
        consulta = consulta.where(PropostaModelo.id != excluir_proposta_id)

    return list(contratos) + list(sessao.scalars(consulta).all())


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
        compromissos_do_associado(sessao, associado.id),
    )
    return associado, data_lib, resultado
