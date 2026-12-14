from datetime import date
from decimal import Decimal

import pytest

from app.domain.score import calcular_score, faixa_por_score, meses_completos

REFERENCIA = date(2027, 3, 1)


@pytest.mark.parametrize(
    "inicio, referencia, esperado",
    [
        (date(2023, 3, 1), REFERENCIA, 48),
        (date(2026, 5, 1), REFERENCIA, 10),
        (date(2014, 1, 10), REFERENCIA, 157),
        (date(2026, 1, 15), date(2026, 2, 14), 0),
        (date(2026, 1, 15), date(2026, 2, 15), 1),
        (date(2027, 4, 1), REFERENCIA, 0),
    ],
)
def test_meses_completos(inicio, referencia, esperado):
    assert meses_completos(inicio, referencia) == esperado


def test_vetor_1_ana():
    assert (
        calcular_score(date(2023, 3, 1), Decimal("6500.00"), False, REFERENCIA) == 626
    )


def test_vetor_4_bruno_limita_meses_em_120():
    assert (
        calcular_score(date(2014, 1, 10), Decimal("12000.00"), False, REFERENCIA) == 800
    )


def test_vetor_5_carla_com_restricao():
    assert calcular_score(date(2026, 5, 1), Decimal("3000.00"), True, REFERENCIA) == 320


@pytest.mark.parametrize(
    "renda, bonus",
    [
        (Decimal("4999.99"), 0),
        (Decimal("5000.00"), 30),
        (Decimal("9999.99"), 30),
        (Decimal("10000.00"), 60),
    ],
)
def test_bonus_de_renda(renda, bonus):
    assert calcular_score(REFERENCIA, renda, False, REFERENCIA) == 500 + bonus


@pytest.mark.parametrize(
    "score, faixa",
    [
        (449, None),
        (450, "C"),
        (599, "C"),
        (600, "B"),
        (749, "B"),
        (750, "A"),
        (1000, "A"),
        (0, None),
    ],
)
def test_faixa_por_score(score, faixa):
    assert faixa_por_score(score) == faixa
