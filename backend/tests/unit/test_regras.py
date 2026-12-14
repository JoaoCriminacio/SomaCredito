from decimal import Decimal

import pytest

from app.domain.regras import Alcada, calcular_comprometimento, decidir_alcada

RENDA = Decimal("10000.00")
OK = Decimal("0.1000")


def test_vetor_1_comprometimento():
    assert calcular_comprometimento(
        Decimal("916.80"), [], Decimal("6500.00")
    ) == Decimal("0.1410")


def test_soma_parcelas_de_contratos_ativos():
    resultado = calcular_comprometimento(
        Decimal("1000.00"), [Decimal("500.00"), Decimal("300.00")], RENDA
    )
    assert resultado == Decimal("0.1800")


def test_arredonda_para_quatro_casas_antes_de_comparar():
    assert calcular_comprometimento(Decimal("3500.40"), [], RENDA) == Decimal("0.3500")


def test_comprometimento_exatamente_no_limite_e_aceito():
    comp = calcular_comprometimento(Decimal("3500.00"), [], RENDA)
    assert comp == Decimal("0.3500")
    assert decidir_alcada("A", Decimal("10000.00"), comp) == (Alcada.AUTOMATICA, None)


def test_comprometimento_acima_do_limite_reprova():
    comp = calcular_comprometimento(Decimal("3501.00"), [], RENDA)
    assert comp == Decimal("0.3501")
    assert decidir_alcada("A", Decimal("10000.00"), comp) == (
        Alcada.REPROVADA,
        "COMPROMETIMENTO_RENDA",
    )


def test_sem_faixa_reprova_por_score():
    assert decidir_alcada(None, Decimal("10000.00"), None) == (
        Alcada.REPROVADA,
        "SCORE_INSUFICIENTE",
    )


@pytest.mark.parametrize(
    "faixa, valor, esperado",
    [
        ("A", "20000.00", Alcada.AUTOMATICA),
        ("A", "20000.01", Alcada.SIMPLES),
        ("A", "50000.00", Alcada.SIMPLES),
        ("A", "50000.01", Alcada.DUPLA),
        ("B", "1000.00", Alcada.SIMPLES),
        ("B", "50000.00", Alcada.SIMPLES),
        ("B", "50000.01", Alcada.DUPLA),
        ("C", "1000.00", Alcada.DUPLA),
    ],
)
def test_alcadas(faixa, valor, esperado):
    alcada, motivo = decidir_alcada(faixa, Decimal(valor), OK)
    assert alcada == esperado
    assert motivo is None


def test_reprovacao_tem_prioridade_sobre_aprovacao_automatica():
    alcada, motivo = decidir_alcada("A", Decimal("5000.00"), Decimal("0.4000"))
    assert (alcada, motivo) == (Alcada.REPROVADA, "COMPROMETIMENTO_RENDA")


def test_comprometimento_ausente_com_faixa_e_erro_de_programacao():
    with pytest.raises(ValueError):
        decidir_alcada("A", Decimal("10000.00"), None)
