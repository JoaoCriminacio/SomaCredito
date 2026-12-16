import os
import uuid

from fastapi.testclient import TestClient

SENHA = os.environ["SEED_SENHA_INICIAL"]
API = "/api/v1"
ANA, BRUNO, CARLA = "52998224725", "11144477735", "39053344705"


def fazer_login(cliente: TestClient, login: str) -> dict:
    r = cliente.post(f"{API}/auth/login", json={"login": login, "senha": SENHA})
    assert r.status_code == 200, r.text
    return r.json()


def autenticar(cliente: TestClient, login: str) -> dict:
    tokens = fazer_login(cliente, login)
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def fixar_relogio(cliente: TestClient, data_hora: str) -> None:
    r = cliente.put(f"{API}/admin/relogio", json={"data_hora": data_hora})
    assert r.status_code == 200, r.text


def nova_chave() -> str:
    return str(uuid.uuid4())


def criar_proposta(
    cliente, auth, login="operador1", cpf=ANA, valor="10000.00", prazo=12
) -> dict:
    r = cliente.post(
        f"{API}/propostas",
        headers=auth(login),
        json={"cpf": cpf, "valor_solicitado": valor, "prazo_meses": prazo},
    )
    assert r.status_code == 201, r.text
    return r.json()


def acao(
    cliente, auth, login, proposta_id, nome, versao, json=None, headers_extra=None
):
    headers = {**auth(login), "If-Match": str(versao), **(headers_extra or {})}
    return cliente.post(
        f"{API}/propostas/{proposta_id}/{nome}", headers=headers, json=json
    )


def reservar(cliente, auth, login, proposta_id):
    return cliente.post(f"{API}/propostas/{proposta_id}/reserva", headers=auth(login))


def submeter(cliente, auth, proposta, login="operador1") -> dict:
    r = acao(cliente, auth, login, proposta["id"], "submeter", proposta["versao"])
    assert r.status_code == 200, r.text
    return r.json()


def aprovar(cliente, auth, login, proposta) -> dict:
    assert reservar(cliente, auth, login, proposta["id"]).status_code == 200
    r = acao(cliente, auth, login, proposta["id"], "aprovar", proposta["versao"])
    assert r.status_code == 200, r.text
    return r.json()


def contrato_do_vetor_1(cliente, auth) -> dict:
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    p = aprovar(cliente, auth, "analista1", p)
    r = acao(
        cliente,
        auth,
        "operador1",
        p["id"],
        "contratar",
        p["versao"],
        headers_extra={"Idempotency-Key": nova_chave()},
    )
    assert r.status_code == 201, r.text
    return r.json()


def pagar(cliente, auth, contrato_id, numero, valor, chave=None):
    return cliente.post(
        f"{API}/contratos/{contrato_id}/parcelas/{numero}/pagamentos",
        headers={**auth("operador1"), "Idempotency-Key": chave or nova_chave()},
        json={"valor": valor},
    )
