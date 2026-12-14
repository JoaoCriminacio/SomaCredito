from datetime import date
from decimal import Decimal

import pytest

from app.domain.erros import ErroDominio
from app.domain.regras import Alcada
from app.domain.simulacao import Associado, simular

REFERENCIA = date(2027, 3, 1)

ANA = Associado("Ana Souza", "52998224725", date(2023, 3, 1), Decimal("6500.00"), False)
BRUNO = Associado(
    "Bruno Lima", "11144477735", date(2014, 1, 10), Decimal("12000.00"), False
)
CARLA = Associado(
    "Carla Dias", "39053344705", date(2026, 5, 1), Decimal("3000.00"), True
)


def simular_padrao(
    associado=ANA, valor="10000.00", prazo=12, liberacao=REFERENCIA, ativas=None
):
    return simular(
        associado, Decimal(valor), prazo, liberacao, REFERENCIA, ativas or []
    )


def test_vetor_1_ana():
    r = simular_padrao(ANA)
    assert r.score == 626
    assert r.faixa == "B"
    assert r.taxa_mensal == Decimal("1.50")
    assert r.parcelas[0].valor == Decimal("916.80")
    assert r.parcelas[-1].valor == Decimal("916.81")
    assert r.iof.total == Decimal("338.00")
    assert r.valor_liquido == Decimal("9662.00")
    assert r.comprometimento == Decimal("0.1410")
    assert r.alcada == Alcada.SIMPLES
    assert r.motivo_reprovacao is None


def test_vetor_4_bruno_aprovacao_automatica():
    r = simular_padrao(BRUNO)
    assert r.score == 800
    assert r.faixa == "A"
    assert r.parcelas[0].valor == Decimal("888.49")
    assert r.alcada == Alcada.AUTOMATICA


def test_vetor_5_carla_score_insuficiente():
    r = simular_padrao(CARLA)
    assert r.score == 320
    assert r.faixa is None
    assert r.parcelas == []
    assert r.alcada == Alcada.REPROVADA
    assert r.motivo_reprovacao == "SCORE_INSUFICIENTE"


def test_reprova_por_comprometimento_e_ainda_assim_devolve_o_valor():
    r = simular_padrao(ANA, ativas=[Decimal("1400.00")])
    assert r.comprometimento == Decimal("0.3564")
    assert r.alcada == Alcada.REPROVADA
    assert r.motivo_reprovacao == "COMPROMETIMENTO_RENDA"


@pytest.mark.parametrize("valor", ["1000.00", "150000.00"])
def test_valor_nos_limites_e_aceito(valor):
    simular_padrao(BRUNO, valor=valor)


@pytest.mark.parametrize("valor", ["999.99", "150000.01", "1000.001", "NaN"])
def test_valor_fora_do_limite(valor):
    with pytest.raises(ErroDominio) as erro:
        simular_padrao(valor=valor)
    assert erro.value.codigo == "VALOR_FORA_LIMITE"


@pytest.mark.parametrize("prazo", [6, 60])
def test_prazo_nos_limites_e_aceito(prazo):
    simular_padrao(BRUNO, prazo=prazo)


@pytest.mark.parametrize("prazo", [5, 61])
def test_prazo_fora_do_limite(prazo):
    with pytest.raises(ErroDominio) as erro:
        simular_padrao(prazo=prazo)
    assert erro.value.codigo == "PRAZO_FORA_LIMITE"


def test_data_de_liberacao_no_passado():
    with pytest.raises(ErroDominio) as erro:
        simular_padrao(liberacao=date(2027, 2, 28))
    assert erro.value.codigo == "DATA_INVALIDA"
