from decimal import Decimal
from enum import Enum

from app.domain.dinheiro import arredondar

LIMITE_COMPROMETIMENTO = Decimal("0.3500")
LIMITE_AUTOMATICA = Decimal("20000.00")
LIMITE_ALCADA_SIMPLES = Decimal("50000.00")


class Alcada(str, Enum):
    REPROVADA = "REPROVADA"
    AUTOMATICA = "AUTOMATICA"
    SIMPLES = "SIMPLES"
    DUPLA = "DUPLA"


def calcular_comprometimento(
    valor_parcela: Decimal, parcelas_ativas: list[Decimal], renda: Decimal
) -> Decimal:
    total = valor_parcela + sum(parcelas_ativas, Decimal("0"))
    return arredondar(total / renda, 4)


def decidir_alcada(
    faixa: str | None, valor: Decimal, comprometimento: Decimal | None
) -> tuple[Alcada, str | None]:
    if faixa is None:
        return Alcada.REPROVADA, "SCORE_INSUFICIENTE"
    if comprometimento is None:
        raise ValueError("comprometimento é obrigatório quando há faixa")
    if comprometimento > LIMITE_COMPROMETIMENTO:
        return Alcada.REPROVADA, "COMPROMETIMENTO_RENDA"
    if faixa == "A" and valor <= LIMITE_AUTOMATICA:
        return Alcada.AUTOMATICA, None
    if faixa in ("A", "B") and valor <= LIMITE_ALCADA_SIMPLES:
        return Alcada.SIMPLES, None
    return Alcada.DUPLA, None
