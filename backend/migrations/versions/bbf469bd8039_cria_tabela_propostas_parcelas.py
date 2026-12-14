"""cria tabela propostas_parcelas

Revision ID: bbf469bd8039
Revises: f7c8f4446bf2
Create Date: 2026-12-14 18:46:46.549776

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bbf469bd8039'
down_revision: Union[str, Sequence[str], None] = 'f7c8f4446bf2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE propostas_parcelas (
            proposta_id  UUID           NOT NULL REFERENCES propostas(id) ON DELETE CASCADE,
            numero       INTEGER        NOT NULL,
            vencimento   DATE           NOT NULL,
            valor        NUMERIC(14, 2) NOT NULL,
            juros        NUMERIC(14, 2) NOT NULL,
            amortizacao  NUMERIC(14, 2) NOT NULL,
            saldo        NUMERIC(14, 2) NOT NULL,
            criado_em    TIMESTAMPTZ    NOT NULL DEFAULT now(),

            PRIMARY KEY (proposta_id, numero),
            CONSTRAINT propostas_parcelas_numero_check CHECK (numero > 0)
        );
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE propostas_parcelas;")
    pass
