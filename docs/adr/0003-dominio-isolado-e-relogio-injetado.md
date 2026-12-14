# 0003 – Domínio isolado e data atual injetada

## Contexto
O teste exige regras de negócio em uma camada de domínio sem dependência de framework, banco ou HTTP, com cálculos testáveis como funções puras. Também exige um relógio injetável (`PUT /admin/relogio`) usado por toda regra que dependa de "agora" ou "hoje", na API e no worker.

## Decisão
- `app/domain/` não importa FastAPI, Pydantic, SQLAlchemy nem nada de infraestrutura. Usa apenas a biblioteca padrão do Python (`decimal`, `datetime`, `dataclasses`, `enum`, `zoneinfo`).
- Modelos do domínio são `@dataclass(frozen=True)` (imutáveis).
- **O domínio nunca consulta a data atual**: "hoje", a data de referência e a lista de feriados chegam como parâmetros. Quem obtém a data atual (do relógio do sistema ou do relógio injetado em ambiente de avaliação) é a camada de aplicação.
- Violações de regra são sinalizadas com `ErroDominio(codigo, mensagem)`, onde `codigo` é o mesmo código de erro do contrato da API (ex.: `VALOR_FORA_LIMITE`).

## Consequências
- Testes de domínio rodam em milissegundos, sem banco nem container.
- O relógio injetável exige apenas uma implementação na camada de aplicação.
- Mudanças de regra ficam concentradas em `app/domain/`, com impacto visível nos testes.