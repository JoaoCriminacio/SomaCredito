from sqlalchemy import select

from app.infra.modelos import AuditoriaModelo
from tests.integracao.apoio import API

DATA = "2027-07-09"
URL = f"{API}/feriados"
CORPO = {"data": DATA, "descricao": "Feriado de teste"}


def test_admin_cria_lista_e_remove_feriado(cliente, auth):
    r = cliente.post(URL, json=CORPO, headers=auth("admin"))
    assert r.status_code == 201
    assert r.json() == CORPO

    datas = [
        f["data"]
        for f in cliente.get(URL, params={"ano": 2027}, headers=auth("admin")).json()
    ]
    assert DATA in datas

    assert cliente.delete(f"{URL}/{DATA}", headers=auth("admin")).status_code == 204
    datas = [
        f["data"]
        for f in cliente.get(URL, params={"ano": 2027}, headers=auth("admin")).json()
    ]
    assert DATA not in datas


def test_feriado_duplicado_da_409(cliente, auth):
    cliente.post(URL, json=CORPO, headers=auth("admin"))
    r = cliente.post(URL, json=CORPO, headers=auth("admin"))
    assert r.status_code == 409
    assert r.json()["codigo"] == "FERIADO_JA_CADASTRADO"


def test_remover_inexistente_da_404(cliente, auth):
    assert cliente.delete(f"{URL}/2027-07-10", headers=auth("admin")).status_code == 404


def test_qualquer_usuario_lista_mas_so_admin_gerencia_feriados(cliente, auth):
    assert cliente.get(URL, headers=auth("analista1")).status_code == 200
    assert cliente.post(URL, json=CORPO, headers=auth("analista1")).status_code == 403


def test_criar_feriado_fica_na_auditoria(cliente, auth, sessao):
    cliente.post(URL, json=CORPO, headers=auth("admin"))
    acao = sessao.scalar(
        select(AuditoriaModelo.acao).where(
            AuditoriaModelo.entidade == "feriado", AuditoriaModelo.entidade_id == DATA
        )
    )
    assert acao == "FERIADO_CRIADO"
