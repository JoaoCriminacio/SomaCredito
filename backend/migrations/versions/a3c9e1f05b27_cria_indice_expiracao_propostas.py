"""cria indice de expiracao em propostas

Revision ID: a3c9e1f05b27
Revises: 857153fb744d
Create Date: 2026-12-14 22:10:00.000000

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a3c9e1f05b27"
down_revision: str | Sequence[str] | None = "857153fb744d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE INDEX propostas_expiracao_idx ON propostas (expira_em)
            WHERE status IN ('EM_ANALISE', 'AGUARDANDO_GERENTE', 'APROVADA', 'PENDENTE_DOCUMENTACAO');
    """)


def downgrade() -> None:
    op.execute("DROP INDEX propostas_expiracao_idx;")
