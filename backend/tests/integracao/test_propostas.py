from sqlalchemy import text

from tests.integracao.apoio import API, autenticar, fixar_relogio

CORPO = {"cpf": "52998224725", "valor_solicitado": "10000.00", "prazo_meses": 12}


def test_operador_cria_proposta_em_rascunho_com_auditoria(cliente, sessao):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    r = cliente.post(
        f"{API}/propostas", json=CORPO, headers=autenticar(cliente, "operador1")
    )

    assert r.status_code == 201
    p = r.json()
    assert p["status"] == "RASCUNHO"
    assert p["versao"] == 1
    assert p["codigo_agencia"] == "073701"
    assert p["cpf"] == "***.982.247-**"
    assert p["criado_em"].startswith("2027-03-01")

    acao = sessao.scalar(
        text(
            "SELECT acao FROM auditoria WHERE entidade = 'proposta' AND entidade_id = :id"
        ),
        {"id": p["id"]},
    )
    assert acao == "PROPOSTA_CRIADA"


def test_analista_nao_cria_proposta(cliente):
    r = cliente.post(
        f"{API}/propostas", json=CORPO, headers=autenticar(cliente, "analista1")
    )
    assert r.status_code == 403
    assert r.json()["codigo"] == "SEM_PERMISSAO"


def test_proposta_herda_agencia_do_operador(cliente):
    r = cliente.post(
        f"{API}/propostas", json=CORPO, headers=autenticar(cliente, "operador.outra")
    )
    assert r.status_code == 201
    assert r.json()["codigo_agencia"] == "073702"
