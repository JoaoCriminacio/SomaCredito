import threading
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from tests.integracao.apoio import (
    API,
    criar_proposta,
    fixar_relogio,
    reservar,
    submeter,
)


def em_paralelo(*funcoes):
    barreira = threading.Barrier(len(funcoes))

    def rodar(funcao):
        barreira.wait()
        return funcao()

    with ThreadPoolExecutor(max_workers=len(funcoes)) as executor:
        futuros = [executor.submit(rodar, f) for f in funcoes]
        return [f.result() for f in futuros]


def post(url, headers, json=None):
    def chamar():
        with TestClient(app) as c:
            return c.post(url, headers=headers, json=json)

    return chamar


def test_duas_aprovacoes_simultaneas_gravam_uma(cliente, auth, sessao):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    reservar(cliente, auth, "analista1", p["id"])

    headers = {**auth("analista1"), "If-Match": str(p["versao"])}
    url = f"{API}/propostas/{p['id']}/aprovar"
    respostas = em_paralelo(post(url, headers), post(url, headers))

    assert sorted(r.status_code for r in respostas) == [200, 409]
    total = sessao.scalar(
        text("SELECT count(*) FROM aprovacoes WHERE proposta_id = :id"), {"id": p["id"]}
    )
    assert total == 1


def test_duas_submissoes_do_mesmo_cpf_respeitam_o_limite(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p1 = criar_proposta(cliente, auth, login="operador1", valor="16000.00")
    p2 = criar_proposta(cliente, auth, login="operador2", valor="16000.00")

    respostas = em_paralelo(
        post(
            f"{API}/propostas/{p1['id']}/submeter",
            {**auth("operador1"), "If-Match": "1"},
        ),
        post(
            f"{API}/propostas/{p2['id']}/submeter",
            {**auth("operador2"), "If-Match": "1"},
        ),
    )

    resultados = sorted(r.json()["status"] for r in respostas)
    assert resultados == ["EM_ANALISE", "REPROVADA"]
    reprovada = next(r.json() for r in respostas if r.json()["status"] == "REPROVADA")
    assert reprovada["motivo_reprovacao"] == "COMPROMETIMENTO_RENDA"
