from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

FUSO_NEGOCIO = ZoneInfo("America/Sao_Paulo")


def eh_dia_util(d: date, feriados: set[date]) -> bool:
    return d.weekday() < 5 and d not in feriados


def proximo_dia_util(d: date, feriados: set[date]) -> date:
    d += timedelta(days=1)
    while not eh_dia_util(d, feriados):
        d += timedelta(days=1)
    return d


def data_liberacao(hoje: date, feriados: set[date]) -> date:
    if eh_dia_util(hoje, feriados):
        return hoje
    else:
        return proximo_dia_util(hoje, feriados)


def prazo_expiracao(data_base: date, feriados: set[date]) -> datetime:
    for _ in range(5):
        data_base = proximo_dia_util(data_base, feriados)
    return datetime.combine(data_base, time(23, 59, 59), tzinfo=FUSO_NEGOCIO)
