from dataclasses import dataclass
from decimal import Decimal

from app.domain.dinheiro import arredondar

IOF_FATOR_FIXO = Decimal("0.0038")
IOF_FATOR_PRAZO = Decimal("0.0025")
IOF_MESES_MAXIMOS = 12


@dataclass(frozen=True)
class Iof:
    fixo: Decimal
    prazo: Decimal
    total: Decimal


def calcular_iof(pv: Decimal, n: int) -> Iof:
    fixo = arredondar(pv * IOF_FATOR_FIXO)
    prazo = arredondar(pv * IOF_FATOR_PRAZO * min(n, IOF_MESES_MAXIMOS))
    return Iof(fixo=fixo, prazo=prazo, total=fixo + prazo)
