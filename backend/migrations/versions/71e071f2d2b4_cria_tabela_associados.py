"""cria tabela associados

Revision ID: 71e071f2d2b4
Revises: f181d6902763
Create Date: 2026-12-14 17:26:59.688585

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '71e071f2d2b4'
down_revision: Union[str, Sequence[str], None] = 'f181d6902763'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE associados (
            id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            nome             VARCHAR(255)     NOT NULL,
            cpf              CHAR(11)         NOT NULL UNIQUE,
            data_associacao  DATE             NOT NULL,
            renda            NUMERIC(14, 2)   NOT NULL,
            possui_restricao BOOLEAN          NOT NULL DEFAULT FALSE,
            criado_em        TIMESTAMPTZ      NOT NULL DEFAULT now(),
            atualizado_em    TIMESTAMPTZ      NOT NULL DEFAULT now(),

            CONSTRAINT associados_cpf_formato_check CHECK (cpf ~ '^[0-9]{11}$'),
            CONSTRAINT associados_renda_check CHECK (renda >= 0)
        );
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE associados;")
    pass
