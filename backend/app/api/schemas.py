import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, StringConstraints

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
    submetida_em: datetime | None = None
    expira_em: datetime | None = None
    criado_em: datetime


class ReservaSaida(BaseModel):
    proposta_id: uuid.UUID
    titular: str | None
    reservada_ate: datetime
    agora_servidor: datetime


class ReprovacaoEntrada(BaseModel):
    motivo: TextoMotivo


class PendenciaEntrada(BaseModel):
    descricao: TextoObrigatorio


class CancelamentoEntrada(BaseModel):
    motivo: str | None = None


class ReservaInfo(BaseModel):
    titular: str | None
    ate: datetime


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
    criado_em: datetime
    expira_em: datetime | None
    reserva: ReservaInfo | None


class PaginaFila(BaseModel):
    itens: list[ItemFila]
    proximo_cursor: str | None


class AprovacaoSaida(BaseModel):
    etapa: int
    usuario: str
    em: datetime


class PendenciaSaida(BaseModel):
    descricao: str
    usuario: str
    em: datetime


class PropostaDetalhe(PropostaSaida):
    associado_nome: str
    iof_total: Decimal | None
    valor_liquido: Decimal | None
    quantidade_pendencias: int
    parcelas: list[ParcelaSaida]
    aprovacoes: list[AprovacaoSaida]
    pendencias: list[PendenciaSaida]
    reserva: ReservaInfo | None
    agora_servidor: datetime
    contrato_id: uuid.UUID | None = None
    criado_por_mim: bool
    reservada_por_mim: bool


class EventoHistorico(BaseModel):
    id: int
    acao: str
    usuario: str | None
    em: datetime
    antes: dict[str, Any] | None
    depois: dict[str, Any] | None


class ParcelaContratoSaida(ParcelaSaida):
    paga_em: datetime | None


class ContratoSaida(BaseModel):
    id: uuid.UUID
    proposta_id: uuid.UUID
    status: str
    valor: Decimal
    taxa_mensal: Decimal
    valor_parcela: Decimal
    iof_total: Decimal
    data_liberacao: date
    criado_em: datetime
    liquidado_em: datetime | None
    valor_liquidacao: Decimal | None
    parcelas_pagas: int
    parcelas: list[ParcelaContratoSaida]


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
