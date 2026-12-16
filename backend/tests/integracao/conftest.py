import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.infra.db import FabricaSessao
from app.main import app
from app.seed import main as rodar_seed
from tests.integracao.apoio import autenticar


@pytest.fixture(scope="session", autouse=True)
def banco_preparado():
    command.upgrade(Config("alembic.ini"), "head")
    rodar_seed()


@pytest.fixture(autouse=True)
def limpar_banco():
    yield
    with FabricaSessao() as s, s.begin():
        s.execute(
            text(
                "TRUNCATE propostas, contratos, sessoes, auditoria, eventos, idempotencia "
                "RESTART IDENTITY CASCADE"
            )
        )
        s.execute(text("DELETE FROM feriados WHERE descricao = 'Feriado de teste'"))
        s.execute(text("UPDATE relogio SET agora = NULL"))


@pytest.fixture
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sessao():
    with FabricaSessao() as s:
        yield s


@pytest.fixture
def auth(cliente):
    cache: dict[str, dict] = {}

    def _auth(login: str) -> dict:
        if login not in cache:
            cache[login] = autenticar(cliente, login)
        return cache[login]

    return _auth
