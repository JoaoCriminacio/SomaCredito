from sqlalchemy import text

from app.seed import main as rodar_seed


def _contar(sessao, tabela):
    return sessao.scalar(text(f"SELECT count(*) FROM {tabela}"))


def test_seed_e_idempotente(sessao):
    antes = {t: _contar(sessao, t) for t in ("usuarios", "associados", "feriados")}
    rodar_seed()
    depois = {t: _contar(sessao, t) for t in ("usuarios", "associados", "feriados")}
    assert antes == depois
    assert depois["usuarios"] == 9
    assert depois["associados"] == 3
