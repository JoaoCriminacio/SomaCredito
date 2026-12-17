import json
import logging

from app.infra.logs import FormatadorJson, mascarar_cpfs, query_segura


def test_mascara_cpf_com_e_sem_pontuacao():
    assert "529.982.247-25" not in mascarar_cpfs("cpf 529.982.247-25")
    assert "52998224725" not in mascarar_cpfs("cpf=52998224725")


def test_nao_mascara_numero_maior_que_cpf():
    assert mascarar_cpfs("id 123456789012345") == "id 123456789012345"


def test_query_esconde_token_e_cpf():
    pares = [("token", "eyJabc"), ("cpf", "52998224725"), ("status", "EM_ANALISE")]
    assert query_segura(pares) == "token=%2A%2A%2A&cpf=%2A%2A%2A&status=EM_ANALISE"


def test_formatador_gera_json_e_mascara_extras():
    registro = logging.makeLogRecord(
        {"msg": "consulta", "levelname": "INFO", "name": "teste"}
    )
    registro.detalhe = "associado 529.982.247-25"
    linha = FormatadorJson().format(registro)

    dados = json.loads(linha)
    assert dados["mensagem"] == "consulta"
    assert "529.982.247-25" not in linha
    assert "982.247" in dados["detalhe"]
