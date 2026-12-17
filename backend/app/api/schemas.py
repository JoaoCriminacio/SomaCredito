import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, PlainSerializer, StringConstraints

from app.domain.calendario import FUSO_NEGOCIO

DataHora = Annotated[
    datetime,
    PlainSerializer(lambda d: d.astimezone(FUSO_NEGOCIO).isoformat(), return_type=str),
]

TextoMotivo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=20)]
TextoObrigatorio = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1)
]


class LoginEntrada(BaseModel):
    login: str
    senha: str


class RefreshEntrada(BaseModel):
    refresh_token: str


class UsuarioSessao(BaseModel):
    nome: str
    perfil: str
    codigo_agencia: str | None


class TokensSaida(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    usuario: UsuarioSessao


class AssociadoSaida(BaseModel):
    id: uuid.UUID
    nome: str
    cpf: str
    data_associacao: date
    renda: Decimal
    possui_restricao: bool


class SimulacaoEntrada(BaseModel):
    cpf: str
    valor_solicitado: Decimal
    prazo_meses: int
    data_liberacao: date | None = None


class ParcelaSaida(BaseModel):
    numero: int
    vencimento: date
    valor: Decimal
    juros: Decimal
    amortizacao: Decimal
    saldo: Decimal


class IofSaida(BaseModel):
    fixo: Decimal
    prazo: Decimal
    total: Decimal


class SimulacaoSaida(BaseModel):
    cpf: str
    valor_solicitado: Decimal
    prazo_meses: int
    data_liberacao: date
    score: int
    faixa: str | None
    taxa_mensal: Decimal | None
    valor_parcela: Decimal | None
    iof: IofSaida | None
    valor_liquido: Decimal | None
    comprometimento: Decimal | None
    alcada: str
    motivo_reprovacao: str | None
    parcelas: list[ParcelaSaida]


class PropostaEntrada(SimulacaoEntrada):
    pass


class PropostaSaida(BaseModel):
    id: uuid.UUID
    status: str
    versao: int
    codigo_agencia: str
    cpf: str
    valor_solicitado: Decimal
    prazo_meses: int
    data_liberacao: date | None
    score: int | None = None
    faixa: str | None = None
    taxa_mensal: Decimal | None = None
    valor_parcela: Decimal | None = None
    comprometimento: Decimal | None = None
    alcada: str | None = None
    motivo_reprovacao: str | None = None
    submetida_em: DataHora | None = None
    expira_em: DataHora | None = None
    criado_em: DataHora


class ReservaSaida(BaseModel):
    proposta_id: uuid.UUID
    titular: str | None
    reservada_ate: DataHora
    agora_servidor: DataHora


class ReprovacaoEntrada(BaseModel):
    motivo: TextoMotivo


class PendenciaEntrada(BaseModel):
    descricao: TextoObrigatorio


class CancelamentoEntrada(BaseModel):
    motivo: str | None = None


class ReservaInfo(BaseModel):
    titular: str | None
    ate: DataHora


class ItemFila(BaseModel):
    id: uuid.UUID
    status: str
    versao: int
    cpf: str
    associado_nome: str
    valor_solicitado: Decimal
    prazo_meses: int
    faixa: str | None
    alcada: str | None
    criado_em: DataHora
    expira_em: DataHora | None
    reserva: ReservaInfo | None


class PaginaFila(BaseModel):
    itens: list[ItemFila]
    proximo_cursor: str | None


class AprovacaoSaida(BaseModel):
    etapa: int
    usuario: str
    em: DataHora


class PendenciaSaida(BaseModel):
    descricao: str
    usuario: str
    em: DataHora


class PropostaDetalhe(PropostaSaida):
    associado_nome: str
    iof_total: Decimal | None
    valor_liquido: Decimal | None
    quantidade_pendencias: int
    parcelas: list[ParcelaSaida]
    aprovacoes: list[AprovacaoSaida]
    pendencias: list[PendenciaSaida]
    reserva: ReservaInfo | None
    agora_servidor: DataHora
    contrato_id: uuid.UUID | None = None
    criado_por_mim: bool
    reservada_por_mim: bool


class EventoHistorico(BaseModel):
    id: int
    acao: str
    usuario: str | None
    em: DataHora
    antes: dict[str, Any] | None
    depois: dict[str, Any] | None


class ParcelaContratoSaida(ParcelaSaida):
    paga_em: DataHora | None


class ContratoSaida(BaseModel):
    id: uuid.UUID
    proposta_id: uuid.UUID
    status: str
    valor: Decimal
    taxa_mensal: Decimal
    valor_parcela: Decimal
    iof_total: Decimal
    data_liberacao: date
    criado_em: DataHora
    liquidado_em: DataHora | None
    valor_liquidacao: Decimal | None
    parcelas_pagas: int
    parcelas: list[ParcelaContratoSaida]
    data_referencia: date


class PagamentoEntrada(BaseModel):
    valor: Decimal


class LiquidacaoSaida(BaseModel):
    data: date
    dia_util: bool
    parcelas_pagas: int
    saldo_devedor: Decimal
    dias: int
    juros: Decimal
    total: Decimal


class FeriadoEntrada(BaseModel):
    data: date
    descricao: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]


class FeriadoSaida(BaseModel):
    data: date
    descricao: str


class ItemAuditoria(BaseModel):
    id: int
    em: DataHora
    usuario: str | None
    login: str | None
    acao: str
    entidade: str
    entidade_id: str | None
    antes: dict[str, Any] | None
    depois: dict[str, Any] | None
    ip: str | None
    request_id: str | None


class PaginaAuditoria(BaseModel):
    itens: list[ItemAuditoria]
    proximo_cursor: str | None
