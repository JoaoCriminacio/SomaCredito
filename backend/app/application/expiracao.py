import logging
import uuid
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application import relogio
from app.application.acoes import aplicar_mudanca, retrato
from app.application.auditoria import ContextoRequisicao
from app.application.propostas import id_usuario_sistema
from app.application.reservas import limpar_reserva
from app.domain.estados import ESTADOS_QUE_EXPIRAM, EXPIRADA
from app.infra.modelos import PropostaModelo

TAMANHO_LOTE = 50
logger = logging.getLogger("expiracao")


def executar_expiracao(
    sessao: Session,
    request_id: str | None = None,
    deve_parar: Callable[[], bool] = lambda: False,
) -> int:
    request_id = request_id or str(uuid.uuid4())
    contexto = ContextoRequisicao(
        usuario_id=id_usuario_sistema(sessao), ip=None, request_id=request_id
    )
    agora = relogio.agora(sessao)
    total = 0

    while not deve_parar():
        lote = sessao.scalars(
            select(PropostaModelo)
            .where(
                PropostaModelo.status.in_(list(ESTADOS_QUE_EXPIRAM)),
                PropostaModelo.expira_em < agora,
            )
            .order_by(PropostaModelo.expira_em)
            .limit(TAMANHO_LOTE)
            .with_for_update(skip_locked=True)
        ).all()
        if not lote:
            break

        for proposta in lote:
            antes = retrato(proposta)
            limpar_reserva(proposta)
            aplicar_mudanca(
                sessao,
                contexto,
                proposta,
                acao="expirar",
                novo_status=EXPIRADA,
                antes=antes,
            )

        sessao.commit()
        total += len(lote)

    logger.info("expiracao: %s propostas expiradas (request_id=%s)", total, request_id)
    return total
