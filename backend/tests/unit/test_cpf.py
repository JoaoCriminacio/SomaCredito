import pytest

from app.domain.cpf import cpf_valido, mascarar_cpf, normalizar_cpf


@pytest.mark.parametrize(
    "cpf",
    [
        "529.982.247-25",
        "111.444.777-35",
        "390.533.447-05",
        "52998224725",
    ],
)
def test_cpfs_validos(cpf):
    assert cpf_valido(cpf) is True


@pytest.mark.parametrize(
    "cpf",
    [
        "529.982.247-35",
        "529.982.247-26",
        "111.111.111-11",
        "000.000.000-00",
        "5299822472",
        "529982247251",
        "529x982y247z25",
        "²29.982.247-25",
        "",
    ],
)
def test_cpfs_invalidos(cpf):
    assert cpf_valido(cpf) is False


def test_normalizar_cpf():
    assert normalizar_cpf("529.982.247-25") == "52998224725"
    assert normalizar_cpf("52998224725") == "52998224725"


@pytest.mark.parametrize("cpf", ["52998224725", "529.982.247-25"])
def test_mascarar_cpf(cpf):
    assert mascarar_cpf(cpf) == "***.982.247-**"
