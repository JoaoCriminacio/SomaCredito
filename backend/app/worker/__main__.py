import logging
import signal
import threading
import uuid
from pathlib import Path

from app.application.expiracao import executar_expiracao
from app.infra.db import FabricaSessao

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("worker")

INTERVALO_SEGUNDOS = 30
ARQUIVO_VIVO = Path("/tmp/worker-vivo")

parar = threading.Event()


def ao_receber_sinal(signum, frame):
    log.info("sinal %s recebido, encerrando...", signum)
    parar.set()


def uma_rodada() -> None:
    request_id = str(uuid.uuid4())
    try:
        with FabricaSessao() as sessao:
            executar_expiracao(sessao, request_id, deve_parar=parar.is_set)
    except Exception:
        log.exception("falha na rodada de expiração (request_id=%s)", request_id)
    finally:
        ARQUIVO_VIVO.touch()


def main():
    signal.signal(signal.SIGTERM, ao_receber_sinal)
    signal.signal(signal.SIGINT, ao_receber_sinal)

    log.info("worker iniciado")
    while not parar.is_set():
        log.info("worker vivo")
        parar.wait(INTERVALO_SEGUNDOS)

    log.info("worker encerrado")


if __name__ == "__main__":
    main()
