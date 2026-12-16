from tests.integracao.apoio import (
    ANA,
    API,
    acao,
    aprovar,
    criar_proposta,
    fixar_relogio,
    nova_chave,
    pagar,
    submeter,
)


def test_fluxo_completo_com_alcada_dupla(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")

    s = cliente.post(
        f"{API}/simulacoes",
        headers=auth("operador1"),
        json={"cpf": ANA, "valor_solicitado": "60000.00", "prazo_meses": 60},
    )
    assert s.status_code == 200
    assert s.json()["alcada"] == "DUPLA"

    p = criar_proposta(cliente, auth, valor="60000.00", prazo=60)
    assert (p["status"], p["versao"]) == ("RASCUNHO", 1)
    p = submeter(cliente, auth, p)
    assert (p["status"], p["versao"]) == ("EM_ANALISE", 2)

    p = aprovar(cliente, auth, "analista1", p)
    assert (p["status"], p["versao"]) == ("AGUARDANDO_GERENTE", 3)
    p = aprovar(cliente, auth, "gerente1", p)
    assert (p["status"], p["versao"]) == ("APROVADA", 4)

    r = acao(
        cliente,
        auth,
        "operador1",
        p["id"],
        "contratar",
        p["versao"],
        headers_extra={"Idempotency-Key": nova_chave()},
    )
    assert r.status_code == 201
    contrato = r.json()
    assert contrato["status"] == "ATIVO"
    assert len(contrato["parcelas"]) == 60

    r = pagar(cliente, auth, contrato["id"], 1, contrato["parcelas"][0]["valor"])
    assert r.status_code == 201
    assert r.json()["parcelas_pagas"] == 1

    fixar_relogio(cliente, "2027-04-15T10:00:00-03:00")
    r = cliente.post(
        f"{API}/contratos/{contrato['id']}/liquidacao", headers=auth("operador1")
    )
    assert r.status_code == 200
    assert r.json()["status"] == "LIQUIDADO"

    detalhe = cliente.get(
        f"{API}/propostas/{p['id']}", headers=auth("operador1")
    ).json()
    assert (detalhe["status"], detalhe["versao"]) == ("CONTRATADA", 5)
