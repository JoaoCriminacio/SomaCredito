import pytest

from tests.integracao.apoio import acao, criar_proposta, fixar_relogio, submeter

MOTIVO = {"motivo": "Associado desistiu do crédito"}


def cancelar(cliente, auth, login, proposta, corpo=None):
    return acao(
        cliente,
        auth,
        login,
        proposta["id"],
        "cancelar",
        proposta["versao"],
        json=corpo,
    )


def em_analise(cliente, auth) -> dict:
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    return submeter(cliente, auth, criar_proposta(cliente, auth))


@pytest.mark.parametrize("corpo", [None, {}, {"motivo": None}, MOTIVO])
def test_rascunho_pode_ser_cancelado_sem_motivo(cliente, auth, corpo):
    r = cancelar(cliente, auth, "operador1", criar_proposta(cliente, auth), corpo)
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELADA"


@pytest.mark.parametrize("corpo", [None, {}, {"motivo": "   "}])
def test_proposta_submetida_exige_motivo(cliente, auth, corpo):
    r = cancelar(cliente, auth, "operador1", em_analise(cliente, auth), corpo)
    assert r.status_code == 422
    assert r.json()["codigo"] == "VALIDACAO_CAMPO"
    assert r.json()["detalhes"][0]["campo"] == "motivo"


@pytest.mark.parametrize("login", ["operador1", "gerente1"])
def test_criador_ou_gerente_cancela_proposta_submetida(cliente, auth, login):
    r = cancelar(cliente, auth, login, em_analise(cliente, auth), MOTIVO)
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELADA"


def test_outro_operador_nao_cancela(cliente, auth):
    r = cancelar(cliente, auth, "operador2", em_analise(cliente, auth), MOTIVO)
    assert r.status_code == 403
    assert r.json()["codigo"] == "SEM_PERMISSAO"


def test_so_quem_criou_cancela_o_rascunho(cliente, auth):
    r = cancelar(cliente, auth, "gerente1", criar_proposta(cliente, auth), MOTIVO)
    assert r.status_code == 403
    assert r.json()["codigo"] == "SEM_PERMISSAO"
