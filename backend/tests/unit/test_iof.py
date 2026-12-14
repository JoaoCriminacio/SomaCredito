from decimal import Decimal

from app.domain.iof import calcular_iof


def test_vetor_1():
    iof = calcular_iof(Decimal("10000.00"), 12)
    assert iof.fixo == Decimal("38.00")
    assert iof.prazo == Decimal("300.00")
    assert iof.total == Decimal("338.00")


def test_vetor_3_prazo_acima_de_12_meses_limita_em_12():
    iof = calcular_iof(Decimal("35000.00"), 24)
    assert iof.fixo == Decimal("133.00")
    assert iof.prazo == Decimal("1050.00")
    assert iof.total == Decimal("1183.00")


def test_prazo_abaixo_de_12_meses_usa_o_proprio_prazo():
    iof = calcular_iof(Decimal("10000.00"), 6)
    assert iof.prazo == Decimal("150.00")


def test_arredonda_cada_parcela_do_iof():
    iof = calcular_iof(Decimal("1234.56"), 6)
    assert iof.fixo == Decimal("4.69")
    assert iof.prazo == Decimal("18.52")
    assert iof.total == Decimal("23.21")
