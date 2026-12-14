from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.cronograma import Parcela
from app.domain.erros import ErroDominio
from app.domain.dinheiro import arredondar, PERCENTUAL_CONVERSAO_TAXA

DIAS_BASE_CALCULO_JUROS = 30


@dataclass(frozen=True)
class Liquidacao:
    saldo_devedor: Decimal
    dias: int
    juros: Decimal
    total: Decimal


def calcular_liquidacao(
    pv: Decimal,
    taxa_mensal: Decimal,
    cronograma: list[Parcela],
    parcelas_pagas: int,
    data_liberacao: date,
    data_liquidacao: date,
) -> Liquidacao:
    if data_liquidacao < data_liberacao:
        raise ErroDominio(
            "DATA_INVALIDA", "A data de liquidação não pode ser anterior à liberação."
        )

    i = taxa_mensal / PERCENTUAL_CONVERSAO_TAXA
    if parcelas_pagas == 0:
        saldo, data_ref = pv, data_liberacao
    else:
        ultima = cronograma[parcelas_pagas - 1]
        saldo, data_ref = ultima.saldo, ultima.vencimento
    dias = max((data_liquidacao - data_ref).days, 0)
    juros = arredondar(saldo * i * dias / DIAS_BASE_CALCULO_JUROS)
    total = saldo + juros
    return Liquidacao(saldo_devedor=saldo, dias=dias, juros=juros, total=total)
