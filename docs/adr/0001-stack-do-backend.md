# 0001 – Stack do backend

## Contexto
O teste permite Python 3.12+ (FastAPI) ou Java 21 (Spring Boot). Exige migrações versionadas (sem criação automática de schema pelo ORM), OpenAPI em `/api/docs`, valores monetários exatos e testes com relatório de cobertura.

## Decisão
- **Python 3.12 + FastAPI**: rotas simples, validação com Pydantic e OpenAPI gerado automaticamente.
- **SQLAlchemy 2** como acesso a dados: suporta `Numeric` ↔ `Decimal`, transações explícitas e `SELECT ... FOR UPDATE [SKIP LOCKED]`, necessários para concorrência e para o worker.
- **Alembic** para migrações versionadas, escritas manualmente.
- **psycopg 3** como driver do PostgreSQL.
- **pytest + pytest-cov** para testes e cobertura.
- **uv** para dependências e versão do Python, com lockfile (`uv.lock`) para builds reproduzíveis.
- **Ruff** para formatação e lint.

## Consequências
- Stack padrão de mercado para FastAPI, com documentação ampla.
- Migrações são código revisável e versionado junto com o projeto.