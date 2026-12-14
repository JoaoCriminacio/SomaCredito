from datetime import date
from decimal import Decimal

TAXA_POR_FAIXA = {"A": Decimal("1.00"), "B": Decimal("1.50"), "C": Decimal("2.00")}


def meses_completos(inicio: date, referencia: date) -> int:
    ano_diferenca = referencia.year - inicio.year
    meses_diferenca = referencia.month - inicio.month
    meses = ano_diferenca * 12 + meses_diferenca
    if referencia.day < inicio.day:
        meses -= 1
    return max(meses, 0)


def calcular_score(
    data_associacao: date, renda: Decimal, possui_restricao: bool, referencia: date
) -> int:
    meses = meses_completos(data_associacao, referencia)

    bonus = 0
    if renda >= Decimal("10000.00"):
        bonus = 60
    elif renda >= Decimal("5000.00"):
        bonus = 30

    score = 500 + 2 * min(meses, 120) + bonus
    if possui_restricao:
        score -= 200
    score = max(0, min(score, 1000))
    return score


def faixa_por_score(score: int) -> str | None:
    if score >= 750:
        return "A"
    elif score >= 600:
        return "B"
    elif score >= 450:
        return "C"
    else:
        return None
