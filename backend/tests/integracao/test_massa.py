import pytest
from sqlalchemy import text

from app.application.expiracao import executar_expiracao
from app.domain.cpf import cpf_valido
from app.seed_massa import main as gerar_massa
from tests.integracao.apoio import ANA, API, BRUNO, CARLA, criar_proposta, submeter


@pytest.fixture
def massa(sessao):
    gerar_massa()
    yield
    sessao.rollback()
    sessao.execute(text("TRUNCATE propostas CASCADE"))
    sessao.execute(text("DELETE FROM associados WHERE nome LIKE '%(massa)'"))
    sessao.execute(text("DELETE FROM usuarios WHERE login LIKE 'massa.%'"))
    sessao.commit()


def test_gera_mil_propostas_em_tres_agencias_sem_duplicar(massa, sessao):
    gerar_massa()
    total, agencias, estados = sessao.execute(
        text(
            "SELECT count(*), count(DISTINCT codigo_agencia), count(DISTINCT status) "
            "FROM propostas"
        )
    ).one()
    assert (total, agencias, estados) == (1000, 3, 8)


def test_massa_usa_cpfs_validos_e_nao_toca_nos_associados_do_seed(massa, sessao):
    cpfs = sessao.scalars(
        text(
            "SELECT DISTINCT a.cpf FROM propostas p "
            "JOIN associados a ON a.id = p.associado_id"
        )
    ).all()
    assert all(cpf_valido(cpf) for cpf in cpfs)
    assert {ANA, BRUNO, CARLA}.isdisjoint(cpfs)


def test_submissao_da_ana_continua_possivel_depois_da_massa(massa, cliente, auth):
    p = submeter(cliente, auth, criar_proposta(cliente, auth))
    assert p["status"] == "EM_ANALISE"
    fila = cliente.get(f"{API}/propostas?status=EM_ANALISE", headers=auth("analista1"))
    assert p["id"] in [item["id"] for item in fila.json()["itens"]]


def test_propostas_em_andamento_nao_nascem_vencidas(massa, sessao):
    assert executar_expiracao(sessao) == 0
