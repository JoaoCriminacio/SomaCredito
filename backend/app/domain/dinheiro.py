from decimal import Decimal, ROUND_HALF_UP


def arredondar(valor: Decimal, casas: int = 2) -> Decimal:
    return valor.quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
