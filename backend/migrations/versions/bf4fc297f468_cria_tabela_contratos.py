"""cria tabela contratos

Revision ID: bf4fc297f468
Revises: 42532d37b1af
Create Date: 2026-12-14 21:54:29.844071

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "bf4fc297f468"
down_revision: Union[str, Sequence[str], None] = "42532d37b1af"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE contratos (
            id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            proposta_id       UUID           NOT NULL UNIQUE REFERENCES propostas(id),
            associado_id      UUID           NOT NULL REFERENCES associados(id),
            codigo_agencia    CHAR(6)        NOT NULL,
            status            VARCHAR(20)    NOT NULL DEFAULT 'ATIVO',
            valor             NUMERIC(14, 2) NOT NULL,
            taxa_mensal       NUMERIC(5, 2)  NOT NULL,
            valor_parcela     NUMERIC(14, 2) NOT NULL,
            iof_total         NUMERIC(14, 2) NOT NULL,
            data_liberacao    DATE           NOT NULL,
            criado_em         TIMESTAMPTZ    NOT NULL DEFAULT now(),
            liquidado_em      TIMESTAMPTZ,
            valor_liquidacao  NUMERIC(14, 2),

            CONSTRAINT contratos_codigo_agencia_formato_check CHECK (codigo_agencia ~ '^[0-9]{6}$'),
            CONSTRAINT contratos_status_check CHECK (status IN ('ATIVO', 'LIQUIDADO')),
            CONSTRAINT contratos_valor_check CHECK (valor > 0),
            CONSTRAINT contratos_liquidacao_check CHECK (status = 'ATIVO' OR liquidado_em IS NOT NULL)
        );

        CREATE INDEX contratos_associado_status_idx ON contratos (associado_id, status);
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE contratos;")
    pass
