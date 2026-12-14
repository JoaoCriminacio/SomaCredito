"""cria tabela sessoes

Revision ID: ecf24c4c0f02
Revises: bbf469bd8039
Create Date: 2026-12-14 19:28:51.119761

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ecf24c4c0f02'
down_revision: Union[str, Sequence[str], None] = 'bbf469bd8039'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE sessoes (
            id          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
            usuario_id  UUID        NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
            token_hash  CHAR(64)    NOT NULL UNIQUE,
            expira_em   TIMESTAMPTZ NOT NULL,
            revogada_em TIMESTAMPTZ,
            criado_em   TIMESTAMPTZ NOT NULL DEFAULT now()
        );

        CREATE INDEX sessoes_usuario_idx ON sessoes (usuario_id);
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE sessoes;")
    pass
