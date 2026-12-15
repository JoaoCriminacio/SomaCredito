"""cria tabela feriados

Revision ID: 3a6e92d534b3
Revises: 71e071f2d2b4
Create Date: 2026-12-14 17:31:51.594537

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3a6e92d534b3"
down_revision: str | Sequence[str] | None = "71e071f2d2b4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE feriados (
            data          DATE PRIMARY KEY,
            descricao     VARCHAR(255) NOT NULL
        );
    """)


def downgrade() -> None:
    op.execute("DROP TABLE feriados;")
