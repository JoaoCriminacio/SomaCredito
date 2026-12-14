"""cria tabela feriados

Revision ID: 3a6e92d534b3
Revises: 71e071f2d2b4
Create Date: 2026-12-14 17:31:51.594537

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3a6e92d534b3'
down_revision: Union[str, Sequence[str], None] = '71e071f2d2b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE feriados (
            data          DATE PRIMARY KEY,
            descricao     VARCHAR(255) NOT NULL,
            criado_em     TIMESTAMPTZ  NOT NULL DEFAULT now(),
            atualizado_em TIMESTAMPTZ  NOT NULL DEFAULT now()
        );
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE feriados;")
    pass
