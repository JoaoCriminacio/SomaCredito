import pytest

from app.domain.erros import ErroDominio
from app.domain.estados import (
    AGUARDANDO_GERENTE,
    APROVADA,
    CANCELADA,
    CONTRATADA,
    EM_ANALISE,
    ESTADOS_FINAIS,
    EXPIRADA,
    PENDENTE_DOCUMENTACAO,
    RASCUNHO,
    REPROVADA,
    TRANSICOES,
    garantir_destino,
    validar_transicao,
)

ACOES_DE_USUARIO = [
    "submeter",
    "aprovar",
    "reprovar",
    "pendenciar",
    "reenviar",
    "cancelar",
    "contratar",
]


@pytest.mark.parametrize("origem, acao, destino", sorted(TRANSICOES))
def test_transicoes_validas(origem, acao, destino):
    validar_transicao(origem, acao)
    garantir_destino(origem, acao, destino)


@pytest.mark.parametrize(
    "status, acao",
    [
        (RASCUNHO, "aprovar"),
        (EM_ANALISE, "submeter"),
        (APROVADA, "reprovar"),
        (AGUARDANDO_GERENTE, "pendenciar"),
        (AGUARDANDO_GERENTE, "cancelar"),
        (PENDENTE_DOCUMENTACAO, "aprovar"),
        (EM_ANALISE, "contratar"),
    ],
)
def test_transicoes_invalidas(status, acao):
    with pytest.raises(ErroDominio) as erro:
        validar_transicao(status, acao)
    assert erro.value.codigo == "TRANSICAO_INVALIDA"
    assert erro.value.detalhes == [{"campo": None, "valor": status}]


@pytest.mark.parametrize("final", sorted(ESTADOS_FINAIS))
@pytest.mark.parametrize("acao", ACOES_DE_USUARIO)
def test_estado_final_nao_aceita_nenhuma_acao(final, acao):
    with pytest.raises(ErroDominio):
        validar_transicao(final, acao)


def test_mensagem_segue_o_exemplo_da_7_1():
    with pytest.raises(ErroDominio) as erro:
        validar_transicao(REPROVADA, "aprovar")
    assert str(erro.value) == "Não é possível aprovar uma proposta no status REPROVADA."


def test_destino_fora_da_tabela_e_erro_de_programacao():
    with pytest.raises(ValueError):
        garantir_destino(RASCUNHO, "submeter", CONTRATADA)


def test_acao_desconhecida_e_erro_de_programacao():
    with pytest.raises(ValueError):
        validar_transicao(RASCUNHO, "voar")


def test_expirar_so_a_partir_dos_estados_que_expiram():
    with pytest.raises(ErroDominio):
        validar_transicao(RASCUNHO, "expirar")
    with pytest.raises(ErroDominio):
        validar_transicao(CANCELADA, "expirar")
    validar_transicao(APROVADA, "expirar")
    assert (APROVADA, "expirar", EXPIRADA) in TRANSICOES
