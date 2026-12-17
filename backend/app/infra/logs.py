import json
import logging
import os
import re
import sys
from datetime import UTC, datetime
from urllib.parse import urlencode

from app.domain.cpf import mascarar_cpf

_CPF = re.compile(r"(?<!\d)(\d{3})\.?(\d{3})\.?(\d{3})-?(\d{2})(?!\d)")

PARAMS_SENSIVEIS = frozenset({"token", "cpf"})

_CAMPOS_PADRAO = frozenset(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


def mascarar_cpfs(texto: str) -> str:
    return _CPF.sub(lambda m: mascarar_cpf("".join(m.groups())), texto)


def query_segura(pares: list[tuple[str, str]]) -> str | None:
    if not pares:
        return None
    return urlencode([(k, "***" if k in PARAMS_SENSIVEIS else v) for k, v in pares])


class FormatadorJson(logging.Formatter):
    def format(self, registro: logging.LogRecord) -> str:
        dados = {
            "momento": datetime.fromtimestamp(registro.created, UTC).isoformat(),
            "nivel": registro.levelname,
            "logger": registro.name,
            "mensagem": registro.getMessage(),
        }
        for chave, valor in vars(registro).items():
            if chave not in _CAMPOS_PADRAO:
                dados[chave] = valor
        if registro.exc_info:
            dados["excecao"] = self.formatException(registro.exc_info)
        return mascarar_cpfs(json.dumps(dados, ensure_ascii=False, default=str))


def configurar_logs() -> None:
    saida = logging.StreamHandler(sys.stdout)
    saida.setFormatter(FormatadorJson())

    raiz = logging.getLogger()
    raiz.handlers[:] = [saida]
    raiz.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

    for nome in ("uvicorn", "uvicorn.error"):
        logger = logging.getLogger(nome)
        logger.handlers[:] = []
        logger.propagate = True

    logging.getLogger("uvicorn.access").disabled = True
