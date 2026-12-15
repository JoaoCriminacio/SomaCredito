import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError


def _inserir_registro(sessao):
    sessao.execute(
        text("INSERT INTO auditoria (acao, entidade) VALUES ('TESTE', 'teste')")
    )
    sessao.commit()


def test_auditoria_nao_aceita_update(sessao):
    _inserir_registro(sessao)
    with pytest.raises(DBAPIError, match="somente inclusão"):
        sessao.execute(text("UPDATE auditoria SET acao = 'ALTERADA'"))
    sessao.rollback()


def test_auditoria_nao_aceita_delete(sessao):
    _inserir_registro(sessao)
    with pytest.raises(DBAPIError, match="somente inclusão"):
        sessao.execute(text("DELETE FROM auditoria"))
    sessao.rollback()
