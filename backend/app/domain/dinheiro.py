from decimal import ROUND_HALF_UP, Decimal

PERCENTUAL_CONVERSAO_TAXA = Decimal("100")


def arredondar(valor: Decimal, casas: int = 2) -> Decimal:
    return valor.quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
