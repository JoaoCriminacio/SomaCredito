from datetime import datetime

from app.application import relogio
from tests.integracao.apoio import API, fixar_relogio

URL = f"{API}/admin/relogio"
INSTANTE = "2027-03-01T10:00:00-03:00"


def test_fixa_e_volta_para_a_hora_real(cliente):
    r = cliente.put(URL, json={"data_hora": INSTANTE})
    assert r.status_code == 200
    assert r.json() == {"agora": INSTANTE, "fixado": True}

    r = cliente.put(URL, json={"data_hora": None})
    assert r.status_code == 200
    assert r.json()["fixado"] is False


def test_campo_desconhecido_e_recusado_e_mantem_o_relogio(cliente, sessao):
    fixar_relogio(cliente, INSTANTE)

    r = cliente.put(URL, json={"agora": "2027-05-01T10:00:00-03:00"})

    assert r.status_code == 422
    assert r.json()["codigo"] == "VALIDACAO_CAMPO"
    assert relogio.agora(sessao) == datetime.fromisoformat(INSTANTE)


def test_fora_do_ambiente_de_avaliacao_da_404(cliente, monkeypatch):
    monkeypatch.setenv("APP_ENV", "producao")
    r = cliente.put(URL, json={"data_hora": INSTANTE})
    assert r.status_code == 404
