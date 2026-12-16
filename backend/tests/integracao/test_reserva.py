from tests.integracao.apoio import (
    acao,
    criar_proposta,
    fixar_relogio,
    reservar,
    submeter,
)


def _em_analise(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    return submeter(cliente, auth, criar_proposta(cliente, auth))


def test_outro_analista_nao_reserva(cliente, auth):
    p = _em_analise(cliente, auth)
    assert reservar(cliente, auth, "analista1", p["id"]).status_code == 200
    r = reservar(cliente, auth, "analista2", p["id"])
    assert r.status_code == 423
    assert r.json()["detalhes"][0]["valor"]["titular"] == "Analista 1"


def test_aprovar_sem_reserva(cliente, auth):
    p = _em_analise(cliente, auth)
    r = acao(cliente, auth, "analista1", p["id"], "aprovar", p["versao"])
    assert r.status_code == 423


def test_reserva_vencida_nao_permite_aprovar(cliente, auth):
    p = _em_analise(cliente, auth)
    reservar(cliente, auth, "analista1", p["id"])
    fixar_relogio(cliente, "2027-03-01T10:11:00-03:00")
    r = acao(cliente, auth, "analista1", p["id"], "aprovar", p["versao"])
    assert r.status_code == 423
