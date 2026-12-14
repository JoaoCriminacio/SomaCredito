from datetime import date
from decimal import Decimal

TAXA_POR_FAIXA = {"A": Decimal("1.00"), "B": Decimal("1.50"), "C": Decimal("2.00")}
SCORE_MINIMO_POR_FAIXA = {"A": 750, "B": 600, "C": 450}

RENDA_MINIMA_BONUS_ALTO = Decimal("10000.00")
RENDA_MINIMA_BONUS_MEDIO = Decimal("5000.00")

PONTOS_BONUS_RENDA_ALTO = 60
PONTOS_BONUS_RENDA_MEDIO = 30

SCORE_BASE = 500
PONTOS_POR_MES_ASSOCIACAO = 2
MESES_MAXIMOS_ASSOCIACAO = 120
PENALIDADE_RESTRICAO = 200
SCORE_MINIMO = 0
SCORE_MAXIMO = 1000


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
    if renda >= RENDA_MINIMA_BONUS_ALTO:
        bonus = PONTOS_BONUS_RENDA_ALTO
    elif renda >= RENDA_MINIMA_BONUS_MEDIO:
        bonus = PONTOS_BONUS_RENDA_MEDIO

    score = (
        SCORE_BASE
        + PONTOS_POR_MES_ASSOCIACAO * min(meses, MESES_MAXIMOS_ASSOCIACAO)
        + bonus
    )
    if possui_restricao:
        score -= PENALIDADE_RESTRICAO
    score = max(SCORE_MINIMO, min(score, SCORE_MAXIMO))
    return score


def faixa_por_score(score: int) -> str | None:
    if score >= SCORE_MINIMO_POR_FAIXA["A"]:
        return "A"
    elif score >= SCORE_MINIMO_POR_FAIXA["B"]:
        return "B"
    elif score >= SCORE_MINIMO_POR_FAIXA["C"]:
        return "C"
    else:
        return None
