import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CHAR,
    TIMESTAMP,
    BigInteger,
    Boolean,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

TIMESTAMPTZ = TIMESTAMP(timezone=True)


class Base(DeclarativeBase):
    pass


def _uuid_pk() -> Mapped[uuid.UUID]:
    return mapped_column(
        Uuid, primary_key=True, server_default=text("gen_random_uuid()")
    )


class UsuarioModelo(Base):
    __tablename__ = "usuarios"
    id: Mapped[uuid.UUID] = _uuid_pk()
    nome: Mapped[str] = mapped_column(String(255), nullable=False)
    login: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    perfil: Mapped[str] = mapped_column(String(20), nullable=False)
    codigo_agencia: Mapped[str | None] = mapped_column(String(6))
    ativo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("TRUE")
    )


class AssociadoModelo(Base):
    __tablename__ = "associados"
    id: Mapped[uuid.UUID] = _uuid_pk()
    nome: Mapped[str] = mapped_column(String(255), nullable=False)
    cpf: Mapped[str] = mapped_column(CHAR(11), nullable=False, unique=True)
    data_associacao: Mapped[date] = mapped_column(Date, nullable=False)
    renda: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    possui_restricao: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("FALSE")
    )


class FeriadoModelo(Base):
    __tablename__ = "feriados"
    data: Mapped[date] = mapped_column(Date, primary_key=True)
    descricao: Mapped[str] = mapped_column(String(255), nullable=False)


class PropostaModelo(Base):
    __tablename__ = "propostas"
    id: Mapped[uuid.UUID] = _uuid_pk()
    codigo_agencia: Mapped[str] = mapped_column(CHAR(6), nullable=False)
    associado_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("associados.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    versao: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )
    valor_solicitado: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    prazo_meses: Mapped[int] = mapped_column(Integer, nullable=False)
    data_liberacao: Mapped[date | None] = mapped_column(Date)
    score: Mapped[int | None] = mapped_column(Integer)
    faixa: Mapped[str | None] = mapped_column(CHAR(1))
    taxa_mensal: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    valor_parcela: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    iof_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    valor_liquido: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    comprometimento: Mapped[Decimal | None] = mapped_column(Numeric(6, 4))
    alcada: Mapped[str | None] = mapped_column(String(30))
    motivo_reprovacao: Mapped[str | None] = mapped_column(Text)
    quantidade_pendencias: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    submetida_em: Mapped[datetime | None] = mapped_column(TIMESTAMPTZ)
    expira_em: Mapped[datetime | None] = mapped_column(TIMESTAMPTZ)
    reservada_por: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("usuarios.id", ondelete="SET NULL")
    )
    reservada_ate: Mapped[datetime | None] = mapped_column(TIMESTAMPTZ)
    criado_por: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("usuarios.id"), nullable=False
    )
    criado_em: Mapped[datetime] = mapped_column(TIMESTAMPTZ, nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(
        TIMESTAMPTZ, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class PropostaParcelaModelo(Base):
    __tablename__ = "propostas_parcelas"
    proposta_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("propostas.id", ondelete="CASCADE"), primary_key=True
    )
    numero: Mapped[int] = mapped_column(Integer, primary_key=True)
    vencimento: Mapped[date] = mapped_column(Date, nullable=False)
    valor: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    juros: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    amortizacao: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    saldo: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)


class SessaoModelo(Base):
    __tablename__ = "sessoes"
    id: Mapped[uuid.UUID] = _uuid_pk()
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False, unique=True)
    expira_em: Mapped[datetime] = mapped_column(TIMESTAMPTZ, nullable=False)
    revogada_em: Mapped[datetime | None] = mapped_column(TIMESTAMPTZ)


class AuditoriaModelo(Base):
    __tablename__ = "auditoria"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    usuario_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("usuarios.id"))
    acao: Mapped[str] = mapped_column(Text, nullable=False)
    entidade: Mapped[str] = mapped_column(Text, nullable=False)
    entidade_id: Mapped[str | None] = mapped_column(Text)
    antes: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    depois: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    ip: Mapped[str | None] = mapped_column(INET)
    request_id: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(
        TIMESTAMPTZ, nullable=False, server_default=func.now()
    )


class RelogioModelo(Base):
    __tablename__ = "relogio"
    id: Mapped[int] = mapped_column(
        SmallInteger, primary_key=True, server_default=text("1")
    )
    agora: Mapped[datetime | None] = mapped_column(TIMESTAMPTZ)
