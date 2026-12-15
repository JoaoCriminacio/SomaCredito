from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.cronograma import Parcela, gerar_cronograma
from app.domain.erros import ErroDominio
from app.domain.iof import Iof, calcular_iof
from app.domain.regras import Alcada, calcular_comprometimento, decidir_alcada
from app.domain.score import TAXA_POR_FAIXA, calcular_score, faixa_por_score


VALOR_MINIMO = Decimal("1000.00")
VALOR_MAXIMO = Decimal("150000.00")

PRAZO_MINIMO = 6
PRAZO_MAXIMO = 60


@dataclass(frozen=True)
class Associado:
    nome: str
    cpf: str
    data_associacao: date
    renda: Decimal
    possui_restricao: bool


@dataclass(frozen=True)
class ResultadoSimulacao:
    score: int
    faixa: str | None
    taxa_mensal: Decimal | None
    parcelas: list[Parcela]
    iof: Iof | None
    valor_liquido: Decimal | None
    comprometimento: Decimal | None
    alcada: Alcada
    motivo_reprovacao: str | None


def validar_entrada(
    valor: Decimal, prazo: int, data_liberacao: date | None, referencia: date
) -> None:
    if (
        not valor.is_finite()
        or valor < VALOR_MINIMO
        or valor > VALOR_MAXIMO
        or valor.as_tuple().exponent < -2
    ):
        raise ErroDominio(
            "VALOR_FORA_LIMITE",
            "O valor deve estar entre R$ 1.000,00 e R$ 150.000,00, com até 2 casas decimais.",
        )

    if prazo < PRAZO_MINIMO or prazo > PRAZO_MAXIMO:
        raise ErroDominio("PRAZO_FORA_LIMITE", "O prazo deve estar entre 6 e 60 meses.")

    if data_liberacao is not None and data_liberacao < referencia:
        raise ErroDominio(
            "DATA_INVALIDA", "A data de liberação não pode ser uma data passada."
        )


def simular(
    associado: Associado,
    valor: Decimal,
    prazo: int,
    data_liberacao: date,
    referencia: date,
    parcelas_ativas: list[Decimal],
) -> ResultadoSimulacao:
    validar_entrada(valor, prazo, data_liberacao, referencia)

    score = calcular_score(
        associado.data_associacao,
        associado.renda,
        associado.possui_restricao,
        referencia,
    )
    faixa = faixa_por_score(score)
    if faixa is None:
        alcada, motivo = decidir_alcada(None, valor, None)
        return ResultadoSimulacao(
            score=score,
            faixa=None,
            taxa_mensal=None,
            parcelas=[],
            iof=None,
            valor_liquido=None,
            comprometimento=None,
            alcada=alcada,
            motivo_reprovacao=motivo,
        )

    taxa = TAXA_POR_FAIXA[faixa]
    parcelas = gerar_cronograma(valor, taxa, prazo, data_liberacao)
    iof = calcular_iof(valor, prazo)
    comprometimento = calcular_comprometimento(
        parcelas[0].valor, parcelas_ativas, associado.renda
    )
    alcada, motivo = decidir_alcada(faixa, valor, comprometimento)
    return ResultadoSimulacao(
        score=score,
        faixa=faixa,
        taxa_mensal=taxa,
        parcelas=parcelas,
        iof=iof,
        valor_liquido=valor - iof.total,
        comprometimento=comprometimento,
        alcada=alcada,
        motivo_reprovacao=motivo,
    )
