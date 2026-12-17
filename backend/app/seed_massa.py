import random
import secrets
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.domain.calendario import FUSO_NEGOCIO, data_liberacao, prazo_expiracao
from app.domain.cpf import cpf_valido
from app.domain.estados import ESTADOS_QUE_EXPIRAM
from app.domain.regras import Alcada
from app.domain.simulacao import Associado, simular
from app.infra.db import FabricaSessao
from app.infra.modelos import (
    AssociadoModelo,
    FeriadoModelo,
    PropostaModelo,
    PropostaParcelaModelo,
    UsuarioModelo,
)
from app.seed import gerar_hash

QUANTIDADE = 1000
QUANTIDADE_ASSOCIADOS = 20
PRIMEIRA_BASE_CPF = 900_000_001
MINUTOS_POR_DIA = 24 * 60
AGENCIAS = ["073701", "073702", "073703"]
STATUS = [
    "RASCUNHO",
    "EM_ANALISE",
    "AGUARDANDO_GERENTE",
    "PENDENTE_DOCUMENTACAO",
    "APROVADA",
    "REPROVADA",
    "CANCELADA",
    "EXPIRADA",
]
NOMES = ["Alice", "Caio", "Diego", "Elisa", "Fábio", "Gabriela", "Heitor", "Iara"]
SOBRENOMES = ["Almeida", "Barros", "Castro", "Duarte", "Esteves", "Farias", "Gomes"]


def gerar_cpf(base: int) -> str:
    return next(cpf for dv in range(100) if cpf_valido(cpf := f"{base:09d}{dv:02d}"))


def garantir_associados_da_massa(
    sessao: Session, rng: random.Random
) -> list[AssociadoModelo]:
    linhas = [
        {
            "nome": f"{rng.choice(NOMES)} {rng.choice(SOBRENOMES)} (massa)",
            "cpf": gerar_cpf(PRIMEIRA_BASE_CPF + i),
            "data_associacao": date(2012, 1, 1) + timedelta(days=rng.randint(0, 5000)),
            "renda": Decimal(rng.randint(300_000, 4_000_000)) / 100,
            "possui_restricao": rng.random() < 0.1,
        }
        for i in range(QUANTIDADE_ASSOCIADOS)
    ]
    sessao.execute(
        insert(AssociadoModelo)
        .values(linhas)
        .on_conflict_do_nothing(index_elements=["cpf"])
    )
    cpfs = [linha["cpf"] for linha in linhas]
    return list(
        sessao.scalars(
            select(AssociadoModelo)
            .where(AssociadoModelo.cpf.in_(cpfs))
            .order_by(AssociadoModelo.cpf)
        ).all()
    )


def garantir_operadores_da_massa(sessao: Session) -> dict[str, uuid.UUID]:
    senha_hash = gerar_hash(secrets.token_urlsafe(32))
    linhas = [
        {
            "login": f"massa.{agencia}",
            "nome": f"Operador Massa {agencia}",
            "perfil": "OPERADOR",
            "codigo_agencia": agencia,
            "senha_hash": senha_hash,
        }
        for agencia in AGENCIAS
    ]
    sessao.execute(
        insert(UsuarioModelo)
        .values(linhas)
        .on_conflict_do_nothing(index_elements=["login"])
    )
    logins = [linha["login"] for linha in linhas]
    usuarios = sessao.scalars(
        select(UsuarioModelo).where(UsuarioModelo.login.in_(logins))
    ).all()
    return {u.codigo_agencia: u.id for u in usuarios}


def main() -> None:
    rng = random.Random(42)

    with FabricaSessao() as sessao, sessao.begin():
        operadores = garantir_operadores_da_massa(sessao)

        ja_existentes = sessao.scalar(
            select(func.count())
            .select_from(PropostaModelo)
            .where(PropostaModelo.criado_por.in_(operadores.values()))
        )
        if ja_existentes:
            print(f"massa já existe ({ja_existentes} propostas); nada a fazer")
            return

        associados = garantir_associados_da_massa(sessao, rng)
        feriados = set(sessao.scalars(select(FeriadoModelo.data)).all())
        agora = datetime.now(UTC)

        propostas: list[dict] = []
        parcelas: list[dict] = []

        for _ in range(QUANTIDADE):
            agencia = rng.choice(AGENCIAS)
            modelo = rng.choice(associados)
            associado = Associado(
                modelo.nome,
                modelo.cpf,
                modelo.data_associacao,
                modelo.renda,
                modelo.possui_restricao,
            )
            valor = Decimal(rng.randint(100_000, 15_000_000)) / 100
            prazo = rng.randint(6, 60)
            status = rng.choice(STATUS)
            dias = 5 if status in ESTADOS_QUE_EXPIRAM else 90
            criado_em = agora - timedelta(
                minutes=rng.randint(121, dias * MINUTOS_POR_DIA)
            )
            referencia = criado_em.astimezone(FUSO_NEGOCIO).date()
            liberacao = data_liberacao(referencia, feriados)
            proposta_id = uuid.uuid4()

            proposta = {
                "id": proposta_id,
                "codigo_agencia": agencia,
                "associado_id": modelo.id,
                "criado_por": operadores[agencia],
                "status": status,
                "valor_solicitado": valor,
                "prazo_meses": prazo,
                "data_liberacao": liberacao,
                "criado_em": criado_em,
                "score": None,
                "faixa": None,
                "taxa_mensal": None,
                "valor_parcela": None,
                "iof_total": None,
                "valor_liquido": None,
                "comprometimento": None,
                "alcada": None,
                "motivo_reprovacao": None,
                "submetida_em": None,
                "expira_em": None,
            }

            if status != "RASCUNHO":
                r = simular(associado, valor, prazo, liberacao, referencia, [])
                if r.alcada == Alcada.REPROVADA:
                    proposta["status"] = "REPROVADA"
                submetida_em = criado_em + timedelta(minutes=rng.randint(1, 120))
                proposta.update(
                    score=r.score,
                    faixa=r.faixa,
                    taxa_mensal=r.taxa_mensal,
                    valor_parcela=r.parcelas[0].valor if r.parcelas else None,
                    iof_total=r.iof.total if r.iof else None,
                    valor_liquido=r.valor_liquido,
                    comprometimento=r.comprometimento,
                    alcada=r.alcada.value,
                    motivo_reprovacao=r.motivo_reprovacao,
                    submetida_em=submetida_em,
                    expira_em=prazo_expiracao(
                        submetida_em.astimezone(FUSO_NEGOCIO).date(), feriados
                    ),
                )
                parcelas.extend(
                    {
                        "proposta_id": proposta_id,
                        "numero": p.numero,
                        "vencimento": p.vencimento,
                        "valor": p.valor,
                        "juros": p.juros,
                        "amortizacao": p.amortizacao,
                        "saldo": p.saldo,
                    }
                    for p in r.parcelas
                )

            propostas.append(proposta)

        sessao.execute(insert(PropostaModelo), propostas)
        if parcelas:
            sessao.execute(insert(PropostaParcelaModelo), parcelas)

    print(f"massa gerada: {QUANTIDADE} propostas, {len(parcelas)} parcelas")


if __name__ == "__main__":
    main()
