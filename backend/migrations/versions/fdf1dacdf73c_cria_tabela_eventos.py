"""cria tabela eventos

Revision ID: fdf1dacdf73c
Revises: 6d815168fbf8
Create Date: 2026-12-14 21:54:17.704724

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "fdf1dacdf73c"
down_revision: Union[str, Sequence[str], None] = "6d815168fbf8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE eventos (
            id              BIGSERIAL   PRIMARY KEY,
            codigo_agencia  CHAR(6)     NOT NULL,
            tipo            VARCHAR(50) NOT NULL,
            proposta_id     UUID        REFERENCES propostas(id),
            payload         JSONB       NOT NULL DEFAULT '{}'::jsonb,
            criado_em       TIMESTAMPTZ NOT NULL DEFAULT now(),

            CONSTRAINT eventos_codigo_agencia_formato_check CHECK (codigo_agencia ~ '^[0-9]{6}$')
        );

        CREATE INDEX eventos_agencia_id_idx ON eventos (codigo_agencia, id);
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE eventos;")
    pass
