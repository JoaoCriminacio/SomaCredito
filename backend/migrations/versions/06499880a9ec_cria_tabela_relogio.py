"""cria tabela relogio

Revision ID: 06499880a9ec
Revises: d1db7d84b904
Create Date: 2026-12-14 19:36:13.310532

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "06499880a9ec"
down_revision: Union[str, Sequence[str], None] = "d1db7d84b904"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE relogio (
            id     SMALLINT    PRIMARY KEY DEFAULT 1,
            agora  TIMESTAMPTZ,

            CONSTRAINT relogio_linha_unica_check CHECK (id = 1)
        );

        INSERT INTO relogio (id, agora) VALUES (1, NULL);
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE relogio")
    pass
