"""cria tabela aprovacoes

Revision ID: f32a852504b4
Revises: 06499880a9ec
Create Date: 2026-12-14 21:54:05.829990

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f32a852504b4"
down_revision: Union[str, Sequence[str], None] = "06499880a9ec"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE aprovacoes (
            id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            proposta_id  UUID        NOT NULL REFERENCES propostas(id),
            usuario_id   UUID        NOT NULL REFERENCES usuarios(id),
            etapa        SMALLINT    NOT NULL,
            criado_em    TIMESTAMPTZ NOT NULL DEFAULT now(),

            CONSTRAINT aprovacoes_proposta_etapa_unique UNIQUE (proposta_id, etapa),
            CONSTRAINT aprovacoes_etapa_check CHECK (etapa IN (1, 2))
        );
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE aprovacoes;")
    pass
