from app.domain.cpf import formatar_cpf
from tests.integracao.apoio import ANA, API, criar_proposta

URL = f"{API}/admin/auditoria"


def test_lista_mais_recentes_primeiro_e_filtra_por_entidade(cliente, auth):
    cliente.post(
        f"{API}/admin/feriados",
        json={"data": "2027-07-09", "descricao": "Feriado de teste"},
        headers=auth("admin"),
    )
    criar_proposta(cliente, auth)

    itens = cliente.get(URL, headers=auth("admin")).json()["itens"]
    ids = [i["id"] for i in itens]
    assert ids == sorted(ids, reverse=True)

    so_feriados = cliente.get(
        URL, params={"entidade": "feriado"}, headers=auth("admin")
    ).json()["itens"]
    assert so_feriados and all(i["entidade"] == "feriado" for i in so_feriados)


def test_paginacao_por_cursor_nao_repete_nem_pula(cliente, auth):
    for dia in range(1, 6):
        cliente.post(
            f"{API}/admin/feriados",
            json={"data": f"2027-08-0{dia}", "descricao": "Feriado de teste"},
            headers=auth("admin"),
        )

    primeira = cliente.get(
        URL, params={"entidade": "feriado", "limite": 3}, headers=auth("admin")
    ).json()
    assert len(primeira["itens"]) == 3 and primeira["proximo_cursor"]

    segunda = cliente.get(
        URL,
        params={
            "entidade": "feriado",
            "limite": 3,
            "cursor": primeira["proximo_cursor"],
        },
        headers=auth("admin"),
    ).json()
    assert len(segunda["itens"]) == 2 and segunda["proximo_cursor"] is None

    ids = [i["id"] for i in primeira["itens"] + segunda["itens"]]
    assert len(set(ids)) == 5


def test_periodo_invertido_da_422(cliente, auth):
    r = cliente.get(
        URL, params={"de": "2027-03-10", "ate": "2027-03-01"}, headers=auth("admin")
    )
    assert r.status_code == 422


def test_so_admin_consulta_auditoria(cliente, auth):
    assert cliente.get(URL, headers=auth("gerente1")).status_code == 403


def test_auditoria_nunca_devolve_cpf_aberto(cliente, auth):
    criar_proposta(cliente, auth)
    corpo = cliente.get(URL, headers=auth("admin")).text
    assert ANA not in corpo
    assert formatar_cpf(ANA) not in corpo
