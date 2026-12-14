from dataclasses import dataclass
from decimal import Decimal

from app.domain.dinheiro import arredondar


@dataclass(frozen=True)
class Iof:
    fixo: Decimal
    prazo: Decimal
    total: Decimal


def calcular_iof(pv: Decimal, n: int) -> Iof:
    fixo = arredondar(pv * Decimal("0.0038"))
    prazo = arredondar(pv * Decimal("0.0025") * min(n, 12))
    return Iof(fixo=fixo, prazo=prazo, total=fixo + prazo)
