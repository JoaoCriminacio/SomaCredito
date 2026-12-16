# 0012 – Worker de expiração com fila no PostgreSQL (SKIP LOCKED)

## Contexto
Propostas em análise, aguardando gerente, pendentes ou aprovadas expiram ao fim do 5º dia útil (5.9). A expiração roda num worker separado da API; o teste permite broker ou tabela no Postgres.

## Decisão
- Sem broker: o worker consulta diretamente `propostas` com `expira_em < agora`, em lotes de 50, usando `SELECT ... FOR UPDATE SKIP LOCKED`, e expira cada proposta pelo mesmo caminho das ações (máquina de estados, auditoria com o usuário `sistema` e evento).
- Um commit por lote; no SIGTERM o worker conclui o lote atual e encerra.
- A mesma função é exposta em `POST /admin/jobs/expiracao` (apenas com `APP_ENV=avaliacao`).
- Índice parcial em `expira_em` restrito aos status que podem expirar.
- As ações também rejeitam propostas vencidas (PROPOSTA_EXPIRADA), mesmo antes do job rodar.

## Consequências
- Vários workers podem rodar em paralelo sem processar a mesma proposta.
- A expiração efetiva pode atrasar até um intervalo (30 s), sem impacto na regra, já que as ações verificam o prazo por conta própria.