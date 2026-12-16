import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application import relogio
from app.application.acoes import aplicar_mudanca, carregar_para_acao, retrato
from app.application.auditoria import ContextoRequisicao
from app.application.auth import UsuarioAutenticado
from app.application.simulacoes import carregar_feriados
from app.domain.calendario import data_liberacao as calcular_data_liberacao
from app.domain.cronograma import calcular_vencimentos
from app.domain.erros import ErroDominio
from app.domain.estados import CONTRATADA, validar_transicao
from app.infra.modelos import (
    ContratoModelo,
    ContratoParcelaModelo,
    PropostaParcelaModelo,
)


def contratar(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    proposta_id: uuid.UUID,
    versao: int,
) -> ContratoModelo:
    proposta = carregar_para_acao(sessao, usuario, proposta_id, versao)
    validar_transicao(proposta.status, "contratar")
    antes = retrato(proposta)

    hoje, agora = relogio.hoje(sessao), relogio.agora(sessao)
    data_lib = calcular_data_liberacao(hoje, carregar_feriados(sessao))
    vencimentos = calcular_vencimentos(data_lib, proposta.prazo_meses)

    parcelas_aprovadas = sessao.scalars(
        select(PropostaParcelaModelo)
        .where(PropostaParcelaModelo.proposta_id == proposta.id)
        .order_by(PropostaParcelaModelo.numero)
    ).all()

    contrato = ContratoModelo(
        id=uuid.uuid4(),
        proposta_id=proposta.id,
        associado_id=proposta.associado_id,
        codigo_agencia=proposta.codigo_agencia,
        status="ATIVO",
        valor=proposta.valor_solicitado,
        taxa_mensal=proposta.taxa_mensal,
        valor_parcela=proposta.valor_parcela,
        iof_total=proposta.iof_total,
        data_liberacao=data_lib,
        criado_em=agora,
    )
    sessao.add(contrato)
    sessao.flush()

    for parcela, vencimento in zip(parcelas_aprovadas, vencimentos):
        sessao.add(
            ContratoParcelaModelo(
                contrato_id=contrato.id,
                numero=parcela.numero,
                vencimento=vencimento,
                valor=parcela.valor,
                juros=parcela.juros,
                amortizacao=parcela.amortizacao,
                saldo=parcela.saldo,
            )
        )

    aplicar_mudanca(
        sessao,
        contexto,
        proposta,
        acao="contratar",
        novo_status=CONTRATADA,
        antes=antes,
        extras={"contrato_id": contrato.id, "data_liberacao": data_lib},
    )
    return contrato


def _carregar_contrato(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contrato_id: uuid.UUID,
    travar: bool = False,
) -> ContratoModelo:
    consulta = select(ContratoModelo).where(ContratoModelo.id == contrato_id)
    if travar:
        consulta = consulta.with_for_update()
    contrato = sessao.scalar(consulta)
    if contrato is None or contrato.codigo_agencia != usuario.codigo_agencia:
        raise ErroDominio("NAO_ENCONTRADO", "Contrato não encontrado.")
    return contrato


def montar_contrato(sessao: Session, contrato: ContratoModelo) -> dict[str, Any]:
    parcelas = sessao.scalars(
        select(ContratoParcelaModelo)
        .where(ContratoParcelaModelo.contrato_id == contrato.id)
        .order_by(ContratoParcelaModelo.numero)
    ).all()
    return {
        "id": contrato.id,
        "proposta_id": contrato.proposta_id,
        "status": contrato.status,
        "valor": contrato.valor,
        "taxa_mensal": contrato.taxa_mensal,
        "valor_parcela": contrato.valor_parcela,
        "iof_total": contrato.iof_total,
        "data_liberacao": contrato.data_liberacao,
        "criado_em": contrato.criado_em,
        "liquidado_em": contrato.liquidado_em,
        "valor_liquidacao": contrato.valor_liquidacao,
        "parcelas_pagas": sum(1 for p in parcelas if p.paga_em is not None),
        "parcelas": [
            {
                "numero": p.numero,
                "vencimento": p.vencimento,
                "valor": p.valor,
                "juros": p.juros,
                "amortizacao": p.amortizacao,
                "saldo": p.saldo,
                "paga_em": p.paga_em,
            }
            for p in parcelas
        ],
    }


def obter_contrato(
    sessao: Session, usuario: UsuarioAutenticado, contrato_id: uuid.UUID
) -> dict[str, Any]:
    return montar_contrato(sessao, _carregar_contrato(sessao, usuario, contrato_id))
