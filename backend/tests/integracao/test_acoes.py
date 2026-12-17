import pytest
from sqlalchemy import text

from tests.integracao.apoio import (
    ANA,
    API,
    CARLA,
    acao,
    aprovar,
    criar_proposta,
    fixar_relogio,
    reservar,
    submeter,
)


def _em_dupla_aguardando_gerente(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = submeter(
        cliente, auth, criar_proposta(cliente, auth, valor="60000.00", prazo=60)
    )
    return aprovar(cliente, auth, "gerente1", p)


def test_versao_desatualizada_da_409(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    reservar(cliente, auth, "analista1", p["id"])
    r = acao(cliente, auth, "analista1", p["id"], "aprovar", versao=1)
    assert r.status_code == 409
    assert r.json()["codigo"] == "CONFLITO_VERSAO"
    assert r.json()["detalhes"] == [{"campo": "versao", "valor": 2}]


def test_mesmo_gerente_nas_duas_etapas(cliente, auth):
    p = _em_dupla_aguardando_gerente(cliente, auth)
    reservar(cliente, auth, "gerente1", p["id"])
    r = acao(cliente, auth, "gerente1", p["id"], "aprovar", p["versao"])
    assert r.status_code == 403
    assert r.json()["codigo"] == "SEGREGACAO_FUNCOES"


MOTIVO = {"motivo": "Renda declarada não foi comprovada"}


@pytest.mark.parametrize("nome, corpo", [("aprovar", None), ("reprovar", MOTIVO)])
@pytest.mark.parametrize(
    "login, codigo",
    [
        ("operador1", "SEGREGACAO_FUNCOES"),
        ("operador2", "ALCADA_INSUFICIENTE"),
        ("admin", "SEM_PERMISSAO"),
    ],
)
@pytest.mark.parametrize("segunda_etapa", [False, True])
def test_quem_nao_pode_decidir(
    cliente, auth, nome, corpo, login, codigo, segunda_etapa
):
    if segunda_etapa:
        p = _em_dupla_aguardando_gerente(cliente, auth)
    else:
        fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
        p = submeter(cliente, auth, criar_proposta(cliente, auth))

    r = acao(cliente, auth, login, p["id"], nome, p["versao"], json=corpo)

    assert r.status_code == 403
    assert r.json()["codigo"] == codigo


def test_operador_de_outra_agencia_recebe_404_ao_decidir(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    r = acao(cliente, auth, "operador.outra", p["id"], "aprovar", p["versao"])
    assert r.status_code == 404


def test_analista_nao_reprova_na_segunda_etapa(cliente, auth):
    p = _em_dupla_aguardando_gerente(cliente, auth)
    r = acao(cliente, auth, "analista1", p["id"], "reprovar", p["versao"], json=MOTIVO)
    assert r.status_code == 403
    assert r.json()["codigo"] == "ALCADA_INSUFICIENTE"


def test_analista_nao_atua_na_segunda_etapa(cliente, auth):
    p = _em_dupla_aguardando_gerente(cliente, auth)
    r = reservar(cliente, auth, "analista1", p["id"])
    assert r.status_code == 403
    assert r.json()["codigo"] == "ALCADA_INSUFICIENTE"


def test_aprovar_proposta_reprovada(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = submeter(cliente, auth, criar_proposta(cliente, auth, cpf=CARLA))
    assert p["status"] == "REPROVADA"
    r = acao(cliente, auth, "analista1", p["id"], "aprovar", p["versao"])
    assert r.status_code == 422
    assert r.json()["codigo"] == "TRANSICAO_INVALIDA"


def test_reprovar_com_motivo_curto(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    reservar(cliente, auth, "analista1", p["id"])
    r = acao(
        cliente,
        auth,
        "analista1",
        p["id"],
        "reprovar",
        p["versao"],
        json={"motivo": "curto"},
    )
    assert r.status_code == 422
    assert r.json()["codigo"] == "VALIDACAO_CAMPO"
    assert r.json()["mensagem"] == "O campo motivo deve ter pelo menos 20 caracteres."


def test_terceira_pendencia_reprova(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    for rodada in range(1, 4):
        reservar(cliente, auth, "analista1", p["id"])
        r = acao(
            cliente,
            auth,
            "analista1",
            p["id"],
            "pendenciar",
            p["versao"],
            json={"descricao": f"Falta comprovante {rodada}"},
        )
        assert r.status_code == 200
        p = r.json()
        if rodada < 3:
            assert p["status"] == "PENDENTE_DOCUMENTACAO"
            p = acao(
                cliente, auth, "operador1", p["id"], "reenviar", p["versao"]
            ).json()
            assert p["status"] == "EM_ANALISE"
    assert p["status"] == "REPROVADA"
    assert p["motivo_reprovacao"] == "PENDENCIAS_EXCEDIDAS"


def test_outra_agencia_nao_enxerga(cliente, auth):
    fixar_relogio(cliente, "2027-03-01T10:00:00-03:00")
    p = criar_proposta(cliente, auth)
    r = cliente.get(f"{API}/propostas/{p['id']}", headers=auth("operador.outra"))
    assert r.status_code == 404
    fila = cliente.get(f"{API}/propostas", headers=auth("operador.outra")).json()
    assert fila["itens"] == []


def test_renda_alterada_em_aguardando_gerente_nao_muda_a_analise(cliente, auth, sessao):
    p = _em_dupla_aguardando_gerente(cliente, auth)
    antes = cliente.get(f"{API}/propostas/{p['id']}", headers=auth("gerente2")).json()
    try:
        sessao.execute(
            text("UPDATE associados SET renda = 1000 WHERE cpf = :cpf"), {"cpf": ANA}
        )
        sessao.commit()
        p = aprovar(cliente, auth, "gerente2", p)
        assert p["status"] == "APROVADA"
        assert p["score"] == antes["score"]
        assert p["comprometimento"] == antes["comprometimento"]
    finally:
        sessao.execute(
            text("UPDATE associados SET renda = 6500 WHERE cpf = :cpf"), {"cpf": ANA}
        )
        sessao.commit()
