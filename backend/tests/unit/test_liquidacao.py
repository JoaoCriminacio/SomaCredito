from datetime import date
from decimal import Decimal

import pytest

from app.domain.cronograma import gerar_cronograma
from app.domain.erros import ErroDominio
from app.domain.liquidacao import calcular_liquidacao

PV = Decimal("10000.00")
TAXA = Decimal("1.50")
LIBERACAO = date(2027, 3, 1)
CRONOGRAMA = gerar_cronograma(PV, TAXA, 12, LIBERACAO)


def liquidar(pagas: int, data: date):
    return calcular_liquidacao(PV, TAXA, CRONOGRAMA, pagas, LIBERACAO, data)


def test_vetor_2():
    r = liquidar(3, date(2027, 6, 15))
    assert r.saldo_devedor == Decimal("7664.92")
    assert r.dias == 15
    assert r.juros == Decimal("57.49")
    assert r.total == Decimal("7722.41")


def test_nenhuma_parcela_paga_usa_pv_e_data_de_liberacao():
    r = liquidar(0, date(2027, 3, 16))
    assert r.saldo_devedor == PV
    assert r.dias == 15
    assert r.juros == Decimal("75.00")
    assert r.total == Decimal("10075.00")


def test_liquidacao_no_dia_da_liberacao_nao_tem_juros():
    r = liquidar(0, LIBERACAO)
    assert r.dias == 0
    assert r.total == PV


def test_data_antes_do_vencimento_da_ultima_paga_considera_zero_dias():
    r = liquidar(3, date(2027, 5, 20))
    assert r.dias == 0
    assert r.juros == Decimal("0.00")
    assert r.total == Decimal("7664.92")


def test_arredonda_juros_pro_rata():
    r = liquidar(3, date(2027, 6, 1))
    assert r.dias == 1
    assert r.juros == Decimal("3.83")


def test_data_anterior_a_liberacao_e_invalida():
    with pytest.raises(ErroDominio) as erro:
        liquidar(0, date(2027, 2, 28))
    assert erro.value.codigo == "DATA_INVALIDA"
