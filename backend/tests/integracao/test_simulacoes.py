from tests.integracao.apoio import (
    API,
    autenticar,
    contrato_do_vetor_1,
    criar_proposta,
    fixar_relogio,
    submeter,
)

ANA, BRUNO, CARLA = "52998224725", "11144477735", "39053344705"


def simular(cliente, cpf, valor="10000.00", prazo=12, **extra):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    corpo = {"cpf": cpf, "valor_solicitado": valor, "prazo_meses": prazo, **extra}
    return cliente.post(
        f"{API}/simulacoes", json=corpo, headers=autenticar(cliente, "operador1")
    )


def test_vetor_1_via_api(cliente):
    r = simular(cliente, ANA)
    assert r.status_code == 200
    s = r.json()
    assert s["score"] == 626
    assert s["faixa"] == "B"
    assert s["taxa_mensal"] == "1.50"
    assert s["valor_parcela"] == "916.80"
    assert s["comprometimento"] == "0.1410"
    assert s["iof"]["total"] == "338.00"
    assert s["valor_liquido"] == "9662.00"
    assert s["data_liberacao"] == "2027-03-01"
    assert len(s["parcelas"]) == 12
    assert s["parcelas"][-1]["valor"] == "916.81"
    assert s["parcelas"][-1]["vencimento"] == "2028-02-29"


def test_vetor_4_bruno_aprovacao_automatica(cliente):
    s = simular(cliente, BRUNO).json()
    assert s["valor_parcela"] == "888.49"
    assert s["alcada"] == "AUTOMATICA"


def test_vetor_5_carla_score_insuficiente(cliente):
    s = simular(cliente, CARLA).json()
    assert s["score"] == 320
    assert s["motivo_reprovacao"] == "SCORE_INSUFICIENTE"
    assert s["parcelas"] == []


def test_valor_fora_do_limite(cliente):
    r = simular(cliente, ANA, valor="999.99")
    assert r.status_code == 422
    assert r.json()["codigo"] == "VALOR_FORA_LIMITE"


def test_data_de_liberacao_no_passado(cliente):
    r = simular(cliente, ANA, data_liberacao="2027-02-28")
    assert r.status_code == 422
    assert r.json()["codigo"] == "DATA_INVALIDA"


def test_associado_inexistente_na_simulacao(cliente):
    r = simular(cliente, "12345678909")
    assert r.status_code == 422
    assert r.json()["codigo"] == "ASSOCIADO_NAO_ENCONTRADO"


def test_proposta_em_andamento_nao_entra_na_simulacao(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    assert p["status"] == "EM_ANALISE"

    assert simular(cliente, ANA).json()["comprometimento"] == "0.1410"


def test_contrato_ativo_entra_na_simulacao(cliente, auth):
    contrato_do_vetor_1(cliente, auth)

    assert simular(cliente, ANA).json()["comprometimento"] == "0.2821"


def test_submissao_soma_a_proposta_em_andamento(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    submeter(cliente, auth, criar_proposta(cliente, auth))

    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    assert p["comprometimento"] == "0.2821"
