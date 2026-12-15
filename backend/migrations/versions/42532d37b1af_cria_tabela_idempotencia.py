"""cria tabela idempotencia

Revision ID: 42532d37b1af
Revises: fdf1dacdf73c
Create Date: 2026-12-14 21:54:23.018026

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "42532d37b1af"
down_revision: str | Sequence[str] | None = "fdf1dacdf73c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE idempotencia (
            chave        UUID        NOT NULL,
            usuario_id   UUID        NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
            rota         TEXT        NOT NULL,
            status_http  SMALLINT    NOT NULL,
            corpo        JSONB,
            criado_em    TIMESTAMPTZ NOT NULL DEFAULT now(),

            PRIMARY KEY (chave, usuario_id, rota),
            CONSTRAINT idempotencia_status_http_check CHECK (status_http BETWEEN 100 AND 599)
        );

        CREATE INDEX idempotencia_criado_em_idx ON idempotencia (criado_em);
    """)


def downgrade() -> None:
    op.execute("DROP TABLE idempotencia;")
