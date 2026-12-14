import os
import secrets
from datetime import date
from decimal import Decimal

import bcrypt
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.infra.db import FabricaSessao
from app.infra.modelos import AssociadoModelo, FeriadoModelo, UsuarioModelo

USUARIOS = [
    ("operador1", "Operador 1", "OPERADOR", "073701"),
    ("operador2", "Operador 2", "OPERADOR", "073701"),
    ("analista1", "Analista 1", "ANALISTA", "073701"),
    ("analista2", "Analista 2", "ANALISTA", "073701"),
    ("gerente1", "Gerente 1", "GERENTE", "073701"),
    ("gerente2", "Gerente 2", "GERENTE", "073701"),
    ("operador.outra", "Operador Outra Agência", "OPERADOR", "073702"),
    ("admin", "Administrador", "ADMIN", None),
]

ASSOCIADOS = [
    ("Ana Souza", "52998224725", date(2023, 3, 1), Decimal("6500.00"), False),
    ("Bruno Lima", "11144477735", date(2014, 1, 10), Decimal("12000.00"), False),
    ("Carla Dias", "39053344705", date(2026, 5, 1), Decimal("3000.00"), True),
]

FERIADOS = [
    (date(2027, 1, 1), "Confraternização Universal"),
    (date(2027, 2, 8), "Carnaval"),
    (date(2027, 2, 9), "Carnaval"),
    (date(2027, 3, 26), "Sexta-feira Santa"),
    (date(2027, 4, 21), "Tiradentes"),
    (date(2027, 5, 1), "Dia do Trabalho"),
    (date(2027, 5, 27), "Corpus Christi"),
    (date(2027, 9, 7), "Independência"),
    (date(2027, 10, 12), "Nossa Senhora Aparecida"),
    (date(2027, 11, 2), "Finados"),
    (date(2027, 11, 15), "Proclamação da República"),
    (date(2027, 11, 20), "Consciência Negra"),
    (date(2027, 12, 25), "Natal"),
    (date(2028, 1, 1), "Confraternização Universal"),
    (date(2028, 2, 28), "Carnaval"),
    (date(2028, 2, 29), "Carnaval"),
    (date(2028, 4, 14), "Sexta-feira Santa"),
    (date(2028, 4, 21), "Tiradentes"),
    (date(2028, 5, 1), "Dia do Trabalho"),
    (date(2028, 6, 15), "Corpus Christi"),
    (date(2028, 9, 7), "Independência"),
    (date(2028, 10, 12), "Nossa Senhora Aparecida"),
    (date(2028, 11, 2), "Finados"),
    (date(2028, 11, 15), "Proclamação da República"),
    (date(2028, 11, 20), "Consciência Negra"),
    (date(2028, 12, 25), "Natal"),
]


def gerar_hash(senha: str) -> str:
    return bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()


def semear_usuarios(sessao: Session, senha_inicial: str) -> None:
    hash_inicial = gerar_hash(senha_inicial)
    linhas = [
        {
            "login": login,
            "nome": nome,
            "perfil": perfil,
            "codigo_agencia": agencia,
            "senha_hash": hash_inicial,
        }
        for login, nome, perfil, agencia in USUARIOS
    ]
    linhas.append(
        {
            "login": "sistema",
            "nome": "Sistema",
            "perfil": "SISTEMA",
            "codigo_agencia": None,
            "senha_hash": gerar_hash(secrets.token_urlsafe(32)),
        }
    )

    sessao.execute(
        insert(UsuarioModelo)
        .values(linhas)
        .on_conflict_do_nothing(index_elements=["login"])
    )


def semear_associados(sessao: Session) -> None:
    linhas = [
        {
            "nome": nome,
            "cpf": cpf,
            "data_associacao": data,
            "renda": renda,
            "possui_restricao": restricao,
        }
        for nome, cpf, data, renda, restricao in ASSOCIADOS
    ]
    sessao.execute(
        insert(AssociadoModelo)
        .values(linhas)
        .on_conflict_do_nothing(index_elements=["cpf"])
    )


def semear_feriados(sessao: Session) -> None:
    linhas = [{"data": data, "descricao": descricao} for data, descricao in FERIADOS]
    sessao.execute(
        insert(FeriadoModelo)
        .values(linhas)
        .on_conflict_do_nothing(index_elements=["data"])
    )


def main() -> None:
    senha_inicial = os.environ["SEED_SENHA_INICIAL"]
    with FabricaSessao() as sessao, sessao.begin():
        semear_usuarios(sessao, senha_inicial)
        semear_associados(sessao)
        semear_feriados(sessao)
    print("seed concluído")


if __name__ == "__main__":
    main()
