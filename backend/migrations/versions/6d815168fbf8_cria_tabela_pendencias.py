"""cria tabela pendencias

Revision ID: 6d815168fbf8
Revises: f32a852504b4
Create Date: 2026-12-14 21:54:11.924458

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "6d815168fbf8"
down_revision: Union[str, Sequence[str], None] = "f32a852504b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE pendencias (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            proposta_id  UUID        NOT NULL REFERENCES propostas(id),
            usuario_id   UUID        NOT NULL REFERENCES usuarios(id),
            descricao    TEXT        NOT NULL,
            criado_em    TIMESTAMPTZ NOT NULL DEFAULT now()
        );

        CREATE INDEX pendencias_proposta_idx ON pendencias (proposta_id, criado_em);
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE pendencias;")
    pass
