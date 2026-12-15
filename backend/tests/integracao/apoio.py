import os

from fastapi.testclient import TestClient

SENHA = os.environ["SEED_SENHA_INICIAL"]
API = "/api/v1"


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
