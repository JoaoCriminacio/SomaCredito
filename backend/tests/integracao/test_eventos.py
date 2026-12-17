import json

import pytest
from starlette.requests import Request

from app.api import rotas_eventos
from tests.integracao.apoio import API, criar_proposta

URL = f"{API}/eventos"


@pytest.fixture
def stream_curto(monkeypatch):
    async def desconectou(self):
        ja_consultou = getattr(self.state, "ja_consultou", False)
        self.state.ja_consultou = True
        return ja_consultou

    monkeypatch.setattr(Request, "is_disconnected", desconectou)
    monkeypatch.setattr(rotas_eventos, "INTERVALO_CONSULTA", 0)


def ler_eventos(resposta) -> list[tuple[int, dict]]:
    eventos = []
    for bloco in resposta.text.split("\n\n"):
        if bloco.startswith("id: "):
            linha_id, linha_data = bloco.split("\n")
            eventos.append(
                (
                    int(linha_id.removeprefix("id: ")),
                    json.loads(linha_data.removeprefix("data: ")),
                )
            )
    return eventos


def test_aceita_o_token_no_cabecalho_e_na_url(cliente, auth, stream_curto):
    cabecalho = auth("analista1")
    token = cabecalho["Authorization"].removeprefix("Bearer ")

    for r in (
        cliente.get(URL, headers=cabecalho),
        cliente.get(URL, params={"token": token}),
    ):
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")


def test_sem_token_ou_com_token_invalido_da_401(cliente):
    for r in (
        cliente.get(URL),
        cliente.get(URL, headers={"Authorization": "Bearer invalido"}),
        cliente.get(URL, params={"token": "invalido"}),
    ):
        assert r.status_code == 401
        assert r.json()["codigo"] == "NAO_AUTENTICADO"


def test_admin_nao_acompanha_a_fila(cliente, auth):
    r = cliente.get(URL, headers=auth("admin"))
    assert r.status_code == 403
    assert r.json()["codigo"] == "SEM_PERMISSAO"


def test_reconexao_recupera_so_os_eventos_perdidos(cliente, auth, stream_curto):
    propostas = [criar_proposta(cliente, auth)["id"] for _ in range(3)]

    def receber(ultimo_id):
        r = cliente.get(
            URL, headers=auth("analista1") | {"Last-Event-ID": str(ultimo_id)}
        )
        return ler_eventos(r)

    todos = receber(0)
    assert [dados["proposta_id"] for _, dados in todos] == propostas
    assert receber(todos[0][0]) == todos[1:]


def test_nao_recebe_evento_de_outra_agencia(cliente, auth, stream_curto):
    criar_proposta(cliente, auth)
    da_outra = criar_proposta(cliente, auth, login="operador.outra")

    r = cliente.get(URL, headers=auth("operador.outra") | {"Last-Event-ID": "0"})

    assert [dados["proposta_id"] for _, dados in ler_eventos(r)] == [da_outra["id"]]
