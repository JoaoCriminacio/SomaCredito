"""cria tabela usuarios

Revision ID: f181d6902763
Revises:
Create Date: 2026-12-11 15:06:49.900625

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f181d6902763"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE usuarios (
            id             UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            nome           VARCHAR(255)     NOT NULL,
            login          VARCHAR(50)      NOT NULL UNIQUE,
            senha          VARCHAR(255)     NOT NULL,
            perfil         VARCHAR(20)      NOT NULL,
            codigo_agencia VARCHAR(6),
            ativo          BOOLEAN          NOT NULL DEFAULT TRUE,
            criado_em      TIMESTAMPTZ      NOT NULL DEFAULT now(),
            atualizado_em  TIMESTAMPTZ      NOT NULL DEFAULT now(),

            CONSTRAINT usuarios_perfil_check CHECK (perfil IN ('OPERADOR', 'ANALISTA', 'GERENTE', 'ADMIN', 'SISTEMA')),
            CONSTRAINT usuarios_codigo_agencia_formato_check CHECK (codigo_agencia IS NULL OR codigo_agencia ~ '^[0-9]{6}$'),
            CONSTRAINT usuarios_agencia_obrigatoria_check CHECK (perfil IN ('ADMIN', 'SISTEMA') OR codigo_agencia IS NOT NULL)
        );
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE usuarios;")
    pass
