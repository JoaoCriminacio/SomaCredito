import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.domain.dinheiro import PERCENTUAL_CONVERSAO_TAXA, arredondar

DIAS_PARA_PRIMEIRO_VENCIMENTO = 30


@dataclass(frozen=True)
class Parcela:
    numero: int
    vencimento: date
    valor: Decimal
    juros: Decimal
    amortizacao: Decimal
    saldo: Decimal


def calcular_pmt(pv: Decimal, taxa_mensal: Decimal, n: int) -> Decimal:
    i = taxa_mensal / PERCENTUAL_CONVERSAO_TAXA
    return arredondar(pv * i / (1 - (1 + i) ** -n))


def calcular_vencimentos(data_liberacao: date, n: int) -> list[date]:
    primeiro = data_liberacao + timedelta(days=DIAS_PARA_PRIMEIRO_VENCIMENTO)
    dia = primeiro.day
    vencimentos: list[date] = []
    for k in range(n):
        total = (primeiro.month - 1) + k
        ano = primeiro.year + total // 12
        mes = total % 12 + 1
        ultimo_dia = calendar.monthrange(ano, mes)[1]
        vencimentos.append(date(ano, mes, min(dia, ultimo_dia)))
    return vencimentos


def gerar_cronograma(
    pv: Decimal, taxa_mensal: Decimal, n: int, data_liberacao: date
) -> list[Parcela]:
    i = taxa_mensal / PERCENTUAL_CONVERSAO_TAXA
    pmt = calcular_pmt(pv, taxa_mensal, n)
    vencimentos = calcular_vencimentos(data_liberacao, n)
    saldo = pv
    parcelas: list[Parcela] = []
    for k in range(1, n + 1):
        juros = arredondar(saldo * i)
        if k < n:
            amortizacao = pmt - juros
            valor = pmt
        else:
            amortizacao = saldo
            valor = amortizacao + juros
        saldo = saldo - amortizacao
        parcelas.append(
            Parcela(
                numero=k,
                vencimento=vencimentos[k - 1],
                valor=valor,
                juros=juros,
                amortizacao=amortizacao,
                saldo=saldo,
            )
        )
    return parcelas
