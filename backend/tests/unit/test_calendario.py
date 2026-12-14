from datetime import date, datetime, timedelta

import pytest

from app.domain.calendario import (
    FUSO_NEGOCIO,
    data_liberacao,
    eh_dia_util,
    prazo_expiracao,
    proximo_dia_util,
)

FERIADOS = {
    date(2027, 2, 8),
    date(2027, 2, 9),
    date(2027, 3, 26),
    date(2028, 1, 1),
}


@pytest.mark.parametrize(
    "dia, esperado",
    [
        (date(2027, 3, 1), True),
        (date(2027, 3, 19), True),
        (date(2027, 3, 20), False),
        (date(2027, 3, 21), False),
        (date(2027, 3, 26), False),
    ],
)
def test_eh_dia_util(dia, esperado):
    assert eh_dia_util(dia, FERIADOS) is esperado


@pytest.mark.parametrize(
    "dia, esperado",
    [
        (date(2027, 3, 1), date(2027, 3, 2)),
        (date(2027, 3, 19), date(2027, 3, 22)),
        (date(2027, 3, 25), date(2027, 3, 29)),
        (date(2027, 12, 31), date(2028, 1, 3)),
    ],
)
def test_proximo_dia_util(dia, esperado):
    assert proximo_dia_util(dia, FERIADOS) == esperado


@pytest.mark.parametrize(
    "hoje, esperado",
    [
        (date(2027, 3, 1), date(2027, 3, 1)),
        (date(2027, 2, 6), date(2027, 2, 10)),
        (date(2027, 3, 26), date(2027, 3, 29)),
    ],
)
def test_data_liberacao(hoje, esperado):
    assert data_liberacao(hoje, FERIADOS) == esperado


def test_expiracao_exemplo_do_documento():
    resultado = prazo_expiracao(date(2027, 3, 19), FERIADOS)
    assert resultado == datetime(2027, 3, 29, 23, 59, 59, tzinfo=FUSO_NEGOCIO)


def test_expiracao_atravessando_carnaval():
    resultado = prazo_expiracao(date(2027, 2, 5), FERIADOS)
    assert resultado.date() == date(2027, 2, 16)


def test_expiracao_a_partir_de_sabado():
    resultado = prazo_expiracao(date(2027, 3, 20), FERIADOS)
    assert resultado.date() == date(2027, 3, 29)


def test_expiracao_no_horario_de_brasilia():
    resultado = prazo_expiracao(date(2027, 3, 19), FERIADOS)
    assert resultado.utcoffset() == timedelta(hours=-3)
    assert resultado.isoformat() == "2027-03-29T23:59:59-03:00"
