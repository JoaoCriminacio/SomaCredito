import logging
import signal
import threading
import uuid
from pathlib import Path

from app.application.expiracao import executar_expiracao
from app.infra.db import FabricaSessao
from app.infra.logs import configurar_logs

log = logging.getLogger("app.worker")

INTERVALO_SEGUNDOS = 30
ARQUIVO_VIVO = Path("/tmp/worker-vivo")

parar = threading.Event()


def ao_receber_sinal(signum, frame):
    log.info("sinal recebido, encerrando", extra={"sinal": signum})
    parar.set()


def uma_rodada() -> None:
    request_id = str(uuid.uuid4())
    try:
        with FabricaSessao() as sessao:
            resultado = executar_expiracao(sessao, request_id, deve_parar=parar.is_set)
        log.info(
            "rodada de expiração",
            extra={"request_id": request_id, "resultado": resultado},
        )
    except Exception:
        log.exception("falha na rodada de expiração", extra={"request_id": request_id})
    finally:
        ARQUIVO_VIVO.touch()


def main():
    configurar_logs()
    signal.signal(signal.SIGTERM, ao_receber_sinal)
    signal.signal(signal.SIGINT, ao_receber_sinal)

    log.info("worker iniciado", extra={"intervalo_segundos": INTERVALO_SEGUNDOS})
    while not parar.is_set():
        uma_rodada()
        parar.wait(INTERVALO_SEGUNDOS)

    log.info("worker encerrado")


if __name__ == "__main__":
    main()
