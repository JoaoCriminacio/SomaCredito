"""cria tabela propostas

Revision ID: f7c8f4446bf2
Revises: 3a6e92d534b3
Create Date: 2026-12-14 17:33:31.352572

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f7c8f4446bf2"
down_revision: Union[str, Sequence[str], None] = "3a6e92d534b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE propostas (
            id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            codigo_agencia        CHAR(6)          NOT NULL,
            associado_id          UUID             NOT NULL REFERENCES associados(id),
            status                VARCHAR(30)      NOT NULL,
            versao                INTEGER          NOT NULL DEFAULT 1,
            valor_solicitado      NUMERIC(14, 2)   NOT NULL,
            prazo_meses           INTEGER          NOT NULL,
            data_liberacao        DATE,
            score                 INTEGER,
            faixa                 CHAR(1),
            taxa_mensal           NUMERIC(5, 2),
            valor_parcela         NUMERIC(14, 2),
            iof_total             NUMERIC(14, 2),
            valor_liquido         NUMERIC(14, 2),
            comprometimento       NUMERIC(6, 4),
            alcada                VARCHAR(30),
            motivo_reprovacao     TEXT,
            quantidade_pendencias INTEGER          NOT NULL DEFAULT 0,
            submetida_em          TIMESTAMPTZ,
            expira_em             TIMESTAMPTZ,
            reservada_por         UUID             REFERENCES usuarios(id) ON DELETE SET NULL,
            reservada_ate         TIMESTAMPTZ,
            criado_por            UUID             NOT NULL REFERENCES usuarios(id),
            criado_em             TIMESTAMPTZ      NOT NULL DEFAULT now(),
            atualizado_em         TIMESTAMPTZ      NOT NULL DEFAULT now(),

            CONSTRAINT propostas_codigo_agencia_formato_check CHECK (codigo_agencia ~ '^[0-9]{6}$'),
            CONSTRAINT propostas_status_check CHECK (
                status in (
                    'RASCUNHO', 
                    'EM_ANALISE', 
                    'AGUARDANDO_GERENTE', 
                    'PENDENTE_DOCUMENTACAO', 
                    'CONTRATADA',
                    'APROVADA', 
                    'REPROVADA', 
                    'CANCELADA', 
                    'EXPIRADA'
                )
            ),
            CONSTRAINT propostas_versao_check CHECK (versao > 0),
            CONSTRAINT propostas_faixa_check CHECK (faixa IN ('A', 'B', 'C')),
            CONSTRAINT propostas_valor_check CHECK (valor_solicitado BETWEEN 1000 AND 150000),
            CONSTRAINT propostas_prazo_check CHECK (prazo_meses BETWEEN 6 AND 60),
            CONSTRAINT propostas_alcada_check CHECK (alcada IN ('REPROVADA','AUTOMATICA','SIMPLES','DUPLA'))
        );

        CREATE INDEX propostas_fila_idx ON propostas (codigo_agencia, status, criado_em DESC, id DESC);
        CREATE INDEX propostas_associado_idx ON propostas (associado_id);
    """)
    pass


def downgrade() -> None:
    op.execute("DROP TABLE propostas;")
    pass
