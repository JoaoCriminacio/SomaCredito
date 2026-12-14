"""cria tabela auditoria

Revision ID: d1db7d84b904
Revises: ecf24c4c0f02
Create Date: 2026-12-14 19:32:54.007156

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d1db7d84b904"
down_revision: Union[str, Sequence[str], None] = "ecf24c4c0f02"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE auditoria (
            id           BIGSERIAL   PRIMARY KEY,
            usuario_id   UUID        REFERENCES usuarios(id),
            acao         TEXT        NOT NULL,
            entidade     TEXT        NOT NULL,
            entidade_id  TEXT,
            antes        JSONB,
            depois       JSONB,
            ip           INET,
            request_id   TEXT,
            criado_em    TIMESTAMPTZ NOT NULL DEFAULT now()
        );

        CREATE INDEX auditoria_entidade_idx ON auditoria (entidade, entidade_id);
        CREATE INDEX auditoria_usuario_idx  ON auditoria (usuario_id);
        CREATE INDEX auditoria_data_idx     ON auditoria (criado_em DESC);

        CREATE FUNCTION bloquear_alteracao_auditoria() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'auditoria é somente inclusão';
        END;
        $$ LANGUAGE plpgsql;

        CREATE TRIGGER auditoria_append_only
            BEFORE UPDATE OR DELETE ON auditoria
            FOR EACH ROW EXECUTE FUNCTION bloquear_alteracao_auditoria();
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER auditoria_append_only ON auditoria;
        DROP FUNCTION bloquear_alteracao_auditoria();
        DROP TABLE auditoria;
    """)
