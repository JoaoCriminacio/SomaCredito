from sqlalchemy import text

from tests.integracao.apoio import (
    API,
    acao,
    aprovar,
    contrato_do_vetor_1,
    criar_proposta,
    fixar_relogio,
    nova_chave,
    pagar,
    submeter,
)


def test_contratar_duas_vezes_com_a_mesma_chave(cliente, auth, sessao):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = aprovar(
        cliente,
        auth,
        "analista1",
        submeter(cliente, auth, criar_proposta(cliente, auth)),
    )
    chave = {"Idempotency-Key": nova_chave()}

    r1 = acao(
        cliente,
        auth,
        "operador1",
        p["id"],
        "contratar",
        p["versao"],
        headers_extra=chave,
    )
    r2 = acao(
        cliente,
        auth,
        "operador1",
        p["id"],
        "contratar",
        p["versao"],
        headers_extra=chave,
    )

    assert r1.status_code == r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]
    assert sessao.scalar(text("SELECT count(*) FROM contratos")) == 1


def test_erros_de_pagamento(cliente, auth):
    c = contrato_do_vetor_1(cliente, auth)

    r = pagar(cliente, auth, c["id"], 2, "916.80")
    assert r.json()["codigo"] == "PARCELA_FORA_DE_ORDEM"

    r = pagar(cliente, auth, c["id"], 1, "916.81")
    assert r.json()["codigo"] == "VALOR_PAGAMENTO_DIVERGENTE"


def test_pagamento_repetido_com_a_mesma_chave(cliente, auth, sessao):
    c = contrato_do_vetor_1(cliente, auth)
    chave = nova_chave()
    r1 = pagar(cliente, auth, c["id"], 1, "916.80", chave)
    r2 = pagar(cliente, auth, c["id"], 1, "916.80", chave)
    assert r1.json() == r2.json()
    assert sessao.scalar(text("SELECT count(*) FROM pagamentos")) == 1


def test_vetor_2_via_api(cliente, auth):
    c = contrato_do_vetor_1(cliente, auth)
    for numero in (1, 2, 3):
        assert pagar(cliente, auth, c["id"], numero, "916.80").status_code == 201

    r = cliente.get(
        f"{API}/contratos/{c['id']}/liquidacao",
        params={"data": "2027-06-15"},
        headers=auth("operador1"),
    )
    liq = r.json()
    assert (liq["saldo_devedor"], liq["dias"], liq["juros"], liq["total"]) == (
        "7664.92",
        15,
        "57.49",
        "7722.41",
    )


def test_liquidacao_num_sabado(cliente, auth):
    c = contrato_do_vetor_1(cliente, auth)
    for numero in (1, 2, 3):
        pagar(cliente, auth, c["id"], numero, "916.80")
    liq = cliente.get(
        f"{API}/contratos/{c['id']}/liquidacao",
        params={"data": "2027-06-12"},
        headers=auth("operador1"),
    ).json()
    assert liq["dia_util"] is False
    assert (liq["dias"], liq["juros"], liq["total"]) == (12, "45.99", "7710.91")


def test_contrato_liquidado_nao_aceita_pagamento(cliente, auth):
    c = contrato_do_vetor_1(cliente, auth)
    fixar_relogio(cliente, "2027-03-10T10:00:00-03:00")
    cliente.post(f"{API}/contratos/{c['id']}/liquidacao", headers=auth("operador1"))
    r = pagar(cliente, auth, c["id"], 1, "916.80")
    assert r.json()["codigo"] == "CONTRATO_ENCERRADO"
