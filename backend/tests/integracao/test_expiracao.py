from sqlalchemy import text

from tests.integracao.apoio import (
    API,
    criar_proposta,
    fixar_relogio,
    reservar,
    submeter,
)


def _rodar_job(cliente):
    r = cliente.post(f"{API}/admin/jobs/expiracao")
    assert r.status_code == 200
    return r.json()["expiradas"]


def _submeter_em_19_de_marco(cliente, auth):
    fixar_relogio(cliente, "2027-03-19T10:00:00-03:00")
    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    assert p["expira_em"].startswith("2027-03-29T23:59:59")
    return p


def test_virada_de_meia_noite(cliente, auth):
    p = _submeter_em_19_de_marco(cliente, auth)

    fixar_relogio(cliente, "2027-03-29T23:59:59-03:00")
    assert _rodar_job(cliente) == 0

    fixar_relogio(cliente, "2027-03-30T00:00:00-03:00")
    assert _rodar_job(cliente) == 1
    detalhe = cliente.get(
        f"{API}/propostas/{p['id']}", headers=auth("operador1")
    ).json()
    assert detalhe["status"] == "EXPIRADA"


def test_acao_apos_o_prazo_sem_o_job(cliente, auth):
    p = _submeter_em_19_de_marco(cliente, auth)
    fixar_relogio(cliente, "2027-03-30T00:00:00-03:00")
    r = reservar(cliente, auth, "analista1", p["id"])
    assert r.status_code == 422
    assert r.json()["codigo"] == "PROPOSTA_EXPIRADA"


def test_feriado_cadastrado_depois_nao_muda_o_prazo(cliente, auth, sessao):
    p = _submeter_em_19_de_marco(cliente, auth)
    sessao.execute(
        text(
            "INSERT INTO feriados (data, descricao) VALUES ('2027-03-24', 'Feriado de teste')"
        )
    )
    sessao.commit()
    detalhe = cliente.get(
        f"{API}/propostas/{p['id']}", headers=auth("operador1")
    ).json()
    assert detalhe["expira_em"] == p["expira_em"]
