from decimal import Decimal

from app.domain.dinheiro import arredondar


def test_arredonda_para_duas_casas():
    assert arredondar(Decimal("57.4869")) == Decimal("57.49")


def test_meio_arredonda_para_cima():
    assert arredondar(Decimal("0.125")) == Decimal("0.13")


def test_arredonda_para_quatro_casas():
    assert arredondar(Decimal("0.14104"), 4) == Decimal("0.1410")
