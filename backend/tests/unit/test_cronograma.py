from datetime import date
from decimal import Decimal

import pytest

from app.domain.cronograma import calcular_vencimentos, gerar_cronograma

VETOR_1 = [
    (1, date(2027, 3, 31), "916.80", "150.00", "766.80", "9233.20"),
    (2, date(2027, 4, 30), "916.80", "138.50", "778.30", "8454.90"),
    (3, date(2027, 5, 31), "916.80", "126.82", "789.98", "7664.92"),
    (4, date(2027, 6, 30), "916.80", "114.97", "801.83", "6863.09"),
    (5, date(2027, 7, 31), "916.80", "102.95", "813.85", "6049.24"),
    (6, date(2027, 8, 31), "916.80", "90.74", "826.06", "5223.18"),
    (7, date(2027, 9, 30), "916.80", "78.35", "838.45", "4384.73"),
    (8, date(2027, 10, 31), "916.80", "65.77", "851.03", "3533.70"),
    (9, date(2027, 11, 30), "916.80", "53.01", "863.79", "2669.91"),
    (10, date(2027, 12, 31), "916.80", "40.05", "876.75", "1793.16"),
    (11, date(2028, 1, 31), "916.80", "26.90", "889.90", "903.26"),
    (12, date(2028, 2, 29), "916.81", "13.55", "903.26", "0.00"),
]

VETOR_3 = [
    (1, date(2027, 2, 28), "700.00", "1150.49", "33849.51"),
    (2, date(2027, 3, 28), "676.99", "1173.50", "32676.01"),
    (3, date(2027, 4, 28), "653.52", "1196.97", "31479.04"),
    (4, date(2027, 5, 28), "629.58", "1220.91", "30258.13"),
]


def test_vetor_1_cronograma_completo():
    parcelas = gerar_cronograma(
        Decimal("10000.00"), Decimal("1.50"), 12, date(2027, 3, 1)
    )
    assert len(parcelas) == 12
    for parcela, (numero, venc, valor, juros, amort, saldo) in zip(parcelas, VETOR_1):
        assert parcela.numero == numero
        assert parcela.vencimento == venc
        assert parcela.valor == Decimal(valor)
        assert parcela.juros == Decimal(juros)
        assert parcela.amortizacao == Decimal(amort)
        assert parcela.saldo == Decimal(saldo)


def test_vetor_1_total_de_juros():
    parcelas = gerar_cronograma(
        Decimal("10000.00"), Decimal("1.50"), 12, date(2027, 3, 1)
    )
    assert sum((p.juros for p in parcelas), Decimal(0)) == Decimal("1001.61")


def test_vetor_3():
    parcelas = gerar_cronograma(
        Decimal("35000.00"), Decimal("2.00"), 24, date(2027, 1, 29)
    )
    assert len(parcelas) == 24
    for parcela, (numero, venc, juros, amort, saldo) in zip(parcelas, VETOR_3):
        assert parcela.numero == numero
        assert parcela.vencimento == venc
        assert parcela.juros == Decimal(juros)
        assert parcela.amortizacao == Decimal(amort)
        assert parcela.saldo == Decimal(saldo)
    assert all(p.valor == Decimal("1850.49") for p in parcelas[:-1])
    assert parcelas[-1].valor == Decimal("1850.44")
    assert parcelas[-1].saldo == Decimal("0.00")
    assert all(p.vencimento.day == 28 for p in parcelas)


@pytest.mark.parametrize(
    "liberacao, esperados",
    [
        pytest.param(
            date(2026, 12, 30),
            [date(2027, 1, 29), date(2027, 2, 28), date(2027, 3, 29)],
            id="dia-29",
        ),
        pytest.param(
            date(2027, 12, 30),
            [date(2028, 1, 29), date(2028, 2, 29), date(2028, 3, 29)],
            id="dia-29-bissexto",
        ),
        pytest.param(
            date(2026, 12, 31),
            [date(2027, 1, 30), date(2027, 2, 28), date(2027, 3, 30)],
            id="dia-30",
        ),
        pytest.param(
            date(2027, 12, 31),
            [date(2028, 1, 30), date(2028, 2, 29), date(2028, 3, 30)],
            id="dia-30-bissexto",
        ),
        pytest.param(
            date(2027, 1, 1),
            [
                date(2027, 1, 31),
                date(2027, 2, 28),
                date(2027, 3, 31),
                date(2027, 4, 30),
            ],
            id="dia-31",
        ),
        pytest.param(
            date(2028, 1, 1),
            [
                date(2028, 1, 31),
                date(2028, 2, 29),
                date(2028, 3, 31),
                date(2028, 4, 30),
            ],
            id="dia-31-bissexto",
        ),
    ],
)
def test_vencimento_em_mes_curto_volta_ao_dia_original(liberacao, esperados):
    assert calcular_vencimentos(liberacao, len(esperados)) == esperados
