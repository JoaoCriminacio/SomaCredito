import logging
import signal
import threading

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("worker")

INTERVALO_SEGUNDOS = 30

parar = threading.Event()


def ao_receber_sinal(signum, frame):
    log.info("sinal %s recebido, encerrando...", signum)
    parar.set()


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
