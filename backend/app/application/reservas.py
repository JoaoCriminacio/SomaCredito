import uuid
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application import relogio
from app.application.acoes import carregar_para_acao, retrato
from app.application.auditoria import ContextoRequisicao, registrar_auditoria
from app.application.auth import UsuarioAutenticado
from app.application.eventos import estado_para_evento, registrar_evento
from app.domain.erros import ErroDominio
from app.domain.estados import AGUARDANDO_GERENTE, ESTADOS_RESERVAVEIS
from app.infra.modelos import PropostaModelo, UsuarioModelo

DURACAO_RESERVA = timedelta(minutes=10)


def reserva_ativa(proposta: PropostaModelo, agora: datetime) -> bool:
    return (
        proposta.reservada_por is not None
        and proposta.reservada_ate is not None
        and proposta.reservada_ate > agora
    )


def _nome_usuario(sessao: Session, usuario_id: uuid.UUID | None) -> str | None:
    if usuario_id is None:
        return None
    return sessao.scalar(
        select(UsuarioModelo.nome).where(UsuarioModelo.id == usuario_id)
    )


def _erro_reservada(
    sessao: Session, proposta: PropostaModelo, agora: datetime
) -> ErroDominio:
    ativa = reserva_ativa(proposta, agora)
    return ErroDominio(
        "PROPOSTA_RESERVADA",
        "Esta ação exige que você tenha a reserva da proposta.",
        [
            {
                "campo": "reserva",
                "valor": {
                    "titular": _nome_usuario(sessao, proposta.reservada_por)
                    if ativa
                    else None,
                    "ate": proposta.reservada_ate if ativa else None,
                },
            }
        ],
    )


def exigir_reserva(
    sessao: Session, proposta: PropostaModelo, usuario: UsuarioAutenticado
) -> None:
    agora = relogio.agora(sessao)
    if not (proposta.reservada_por == usuario.id and reserva_ativa(proposta, agora)):
        raise _erro_reservada(sessao, proposta, agora)


def limpar_reserva(proposta: PropostaModelo) -> None:
    proposta.reservada_por = None
    proposta.reservada_ate = None


def reservar(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    proposta_id: uuid.UUID,
) -> tuple[PropostaModelo, str | None]:
    proposta = carregar_para_acao(sessao, usuario, proposta_id, versao_esperada=None)

    if proposta.status not in ESTADOS_RESERVAVEIS:
        raise ErroDominio(
            "TRANSICAO_INVALIDA",
            f"Não é possível reservar uma proposta no status {proposta.status}.",
            [{"campo": None, "valor": proposta.status}],
        )
    if proposta.status == AGUARDANDO_GERENTE and usuario.perfil != "GERENTE":
        raise ErroDominio(
            "ALCADA_INSUFICIENTE", "Somente um gerente pode analisar esta etapa."
        )

    agora = relogio.agora(sessao)
    if reserva_ativa(proposta, agora) and proposta.reservada_por != usuario.id:
        raise _erro_reservada(sessao, proposta, agora)

    antes = retrato(proposta)
    proposta.reservada_por = usuario.id
    proposta.reservada_ate = agora + DURACAO_RESERVA

    nome = _nome_usuario(sessao, usuario.id)
    registrar_auditoria(
        sessao,
        contexto,
        acao="RESERVA_CRIADA",
        entidade="proposta",
        entidade_id=str(proposta.id),
        antes=antes,
        depois=retrato(proposta),
    )
    registrar_evento(
        sessao,
        codigo_agencia=proposta.codigo_agencia,
        tipo="PROPOSTA_RESERVADA",
        proposta_id=proposta.id,
        payload=estado_para_evento(sessao, proposta, relogio.agora(sessao)),
    )
    sessao.commit()
    return proposta, nome


def liberar(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    proposta_id: uuid.UUID,
) -> None:
    proposta = carregar_para_acao(sessao, usuario, proposta_id, versao_esperada=None)
    agora = relogio.agora(sessao)

    if reserva_ativa(proposta, agora) and proposta.reservada_por != usuario.id:
        raise _erro_reservada(sessao, proposta, agora)
    if proposta.reservada_por is None:
        return

    antes = retrato(proposta)
    limpar_reserva(proposta)
    registrar_auditoria(
        sessao,
        contexto,
        acao="RESERVA_LIBERADA",
        entidade="proposta",
        entidade_id=str(proposta.id),
        antes=antes,
        depois=retrato(proposta),
    )
    registrar_evento(
        sessao,
        codigo_agencia=proposta.codigo_agencia,
        tipo="PROPOSTA_RESERVA_LIBERADA",
        proposta_id=proposta.id,
        payload=estado_para_evento(sessao, proposta, relogio.agora(sessao)),
    )
    sessao.commit()
