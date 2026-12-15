from tests.integracao.apoio import API, autenticar


def test_busca_devolve_cpf_mascarado(cliente):
    r = cliente.get(
        f"{API}/associados",
        params={"cpf": "529.982.247-25"},
        headers=autenticar(cliente, "operador1"),
    )
    assert r.status_code == 200
    assert r.json()["nome"] == "Ana Souza"
    assert r.json()["cpf"] == "***.982.247-**"


def test_cpf_invalido(cliente):
    r = cliente.get(
        f"{API}/associados",
        params={"cpf": "529.982.247-26"},
        headers=autenticar(cliente, "operador1"),
    )
    assert r.status_code == 422
    assert r.json()["codigo"] == "CPF_INVALIDO"


def test_cpf_valido_que_nao_existe(cliente):
    r = cliente.get(
        f"{API}/associados",
        params={"cpf": "123.456.789-09"},
        headers=autenticar(cliente, "operador1"),
    )
    assert r.status_code == 404
    assert r.json()["codigo"] == "NAO_ENCONTRADO"
