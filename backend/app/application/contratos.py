import uuid
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application import relogio
from app.application.acoes import aplicar_mudanca, carregar_para_acao, retrato
from app.application.auditoria import ContextoRequisicao, registrar_auditoria
from app.application.auth import UsuarioAutenticado
from app.application.eventos import registrar_evento
from app.application.simulacoes import carregar_feriados
from app.domain.calendario import data_liberacao as calcular_data_liberacao
from app.domain.calendario import eh_dia_util
from app.domain.cronograma import Parcela, calcular_vencimentos
from app.domain.erros import ErroDominio
from app.domain.estados import CONTRATADA, validar_transicao
from app.domain.liquidacao import calcular_liquidacao
from app.infra.modelos import (
    ContratoModelo,
    ContratoParcelaModelo,
    PagamentoModelo,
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
    sessao.flush()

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
        "data_referencia": relogio.hoje(sessao),
    }


def obter_contrato(
    sessao: Session, usuario: UsuarioAutenticado, contrato_id: uuid.UUID
) -> dict[str, Any]:
    return montar_contrato(sessao, _carregar_contrato(sessao, usuario, contrato_id))


def _parcelas(sessao: Session, contrato_id: uuid.UUID) -> list[ContratoParcelaModelo]:
    return list(
        sessao.scalars(
            select(ContratoParcelaModelo)
            .where(ContratoParcelaModelo.contrato_id == contrato_id)
            .order_by(ContratoParcelaModelo.numero)
        ).all()
    )


def _exigir_ativo(contrato: ContratoModelo) -> None:
    if contrato.status == "LIQUIDADO":
        raise ErroDominio("CONTRATO_ENCERRADO", "Este contrato já foi liquidado.")


def registrar_pagamento(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    contrato_id: uuid.UUID,
    numero: int,
    valor: Decimal,
) -> ContratoModelo:
    contrato = _carregar_contrato(sessao, usuario, contrato_id, travar=True)
    _exigir_ativo(contrato)

    parcelas = _parcelas(sessao, contrato.id)
    parcela = next((p for p in parcelas if p.numero == numero), None)
    if parcela is None:
        raise ErroDominio("NAO_ENCONTRADO", "Parcela não encontrada.")

    proxima = next((p.numero for p in parcelas if p.paga_em is None), None)
    if parcela.paga_em is not None or numero != proxima:
        raise ErroDominio(
            "PARCELA_FORA_DE_ORDEM",
            f"A próxima parcela a pagar é a {proxima}.",
            [{"campo": "numero", "valor": numero}],
        )
    if valor != parcela.valor:
        raise ErroDominio(
            "VALOR_PAGAMENTO_DIVERGENTE",
            f"O valor da parcela {numero} é {parcela.valor}.",
            [{"campo": "valor", "valor": valor}],
        )

    agora = relogio.agora(sessao)
    antes = {
        "status": contrato.status,
        "parcelas_pagas": sum(1 for p in parcelas if p.paga_em),
    }

    parcela.paga_em = agora
    sessao.add(
        PagamentoModelo(
            contrato_id=contrato.id,
            numero_parcela=numero,
            valor=parcela.valor,
            criado_por=usuario.id,
            pago_em=agora,
        )
    )

    if all(p.paga_em is not None for p in parcelas):
        contrato.status = "LIQUIDADO"
        contrato.liquidado_em = agora

    registrar_auditoria(
        sessao,
        contexto,
        acao="PAGAMENTO_REGISTRADO",
        entidade="contrato",
        entidade_id=str(contrato.id),
        antes=antes,
        depois={"status": contrato.status, "parcela": numero, "valor": parcela.valor},
    )
    registrar_evento(
        sessao,
        codigo_agencia=contrato.codigo_agencia,
        tipo="CONTRATO_ATUALIZADO",
        proposta_id=contrato.proposta_id,
        payload={
            "contrato_id": contrato.id,
            "status": contrato.status,
            "parcela_paga": numero,
        },
    )
    return contrato


def _calcular_liquidacao(
    sessao: Session, contrato: ContratoModelo, data_l: date
) -> dict[str, Any]:
    parcelas = _parcelas(sessao, contrato.id)
    cronograma = [
        Parcela(p.numero, p.vencimento, p.valor, p.juros, p.amortizacao, p.saldo)
        for p in parcelas
    ]
    pagas = sum(1 for p in parcelas if p.paga_em is not None)

    r = calcular_liquidacao(
        contrato.valor,
        contrato.taxa_mensal,
        cronograma,
        pagas,
        contrato.data_liberacao,
        data_l,
    )
    return {
        "data": data_l,
        "dia_util": eh_dia_util(data_l, carregar_feriados(sessao)),
        "parcelas_pagas": pagas,
        "saldo_devedor": r.saldo_devedor,
        "dias": r.dias,
        "juros": r.juros,
        "total": r.total,
    }


def simular_liquidacao(
    sessao: Session, usuario: UsuarioAutenticado, contrato_id: uuid.UUID, data_l: date
) -> dict[str, Any]:
    contrato = _carregar_contrato(sessao, usuario, contrato_id)
    _exigir_ativo(contrato)
    return _calcular_liquidacao(sessao, contrato, data_l)


def liquidar(
    sessao: Session,
    usuario: UsuarioAutenticado,
    contexto: ContextoRequisicao,
    contrato_id: uuid.UUID,
) -> ContratoModelo:
    contrato = _carregar_contrato(sessao, usuario, contrato_id, travar=True)
    _exigir_ativo(contrato)

    resultado = _calcular_liquidacao(sessao, contrato, relogio.hoje(sessao))
    antes = {"status": contrato.status}
    contrato.status = "LIQUIDADO"
    contrato.liquidado_em = relogio.agora(sessao)
    contrato.valor_liquidacao = resultado["total"]

    registrar_auditoria(
        sessao,
        contexto,
        acao="CONTRATO_LIQUIDADO",
        entidade="contrato",
        entidade_id=str(contrato.id),
        antes=antes,
        depois=resultado,
    )
    registrar_evento(
        sessao,
        codigo_agencia=contrato.codigo_agencia,
        tipo="CONTRATO_ATUALIZADO",
        proposta_id=contrato.proposta_id,
        payload={"contrato_id": contrato.id, "status": "LIQUIDADO"},
    )
    sessao.commit()
    return contrato
