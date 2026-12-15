"""cria tabela contrato_parcelas

Revision ID: 17f116389f6d
Revises: bf4fc297f468
Create Date: 2026-12-14 21:54:35.657169

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "17f116389f6d"
down_revision: str | Sequence[str] | None = "bf4fc297f468"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE contrato_parcelas (
            contrato_id  UUID           NOT NULL REFERENCES contratos(id),
            numero       INTEGER        NOT NULL,
            vencimento   DATE           NOT NULL,
            valor        NUMERIC(14, 2) NOT NULL,
            juros        NUMERIC(14, 2) NOT NULL,
            amortizacao  NUMERIC(14, 2) NOT NULL,
            saldo        NUMERIC(14, 2) NOT NULL,
            paga_em      TIMESTAMPTZ,

            PRIMARY KEY (contrato_id, numero),
            CONSTRAINT contrato_parcelas_numero_check CHECK (numero > 0)
        );
    """)


def downgrade() -> None:
    op.execute("DROP TABLE contrato_parcelas;")
