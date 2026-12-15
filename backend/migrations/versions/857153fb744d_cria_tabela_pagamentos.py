"""cria tabela pagamentos

Revision ID: 857153fb744d
Revises: 17f116389f6d
Create Date: 2026-12-14 21:54:42.682148

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "857153fb744d"
down_revision: Union[str, Sequence[str], None] = "17f116389f6d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE pagamentos (
            id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            contrato_id     UUID           NOT NULL,
            numero_parcela  INTEGER        NOT NULL,
            valor           NUMERIC(14, 2) NOT NULL,
            criado_por      UUID           NOT NULL REFERENCES usuarios(id),
            pago_em         TIMESTAMPTZ    NOT NULL DEFAULT now(),

            FOREIGN KEY (contrato_id, numero_parcela) REFERENCES contrato_parcelas (contrato_id, numero),
            CONSTRAINT pagamentos_valor_check CHECK (valor > 0),
            CONSTRAINT pagamentos_parcela_unica UNIQUE (contrato_id, numero_parcela)
        );
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE pagamentos;")
    pass
