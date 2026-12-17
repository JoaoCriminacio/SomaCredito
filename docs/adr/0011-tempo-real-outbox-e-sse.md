# 0011 – Tempo real: outbox no Postgres + SSE com polling

## Contexto
Mudanças de status, reservas e novas propostas devem chegar aos usuários da mesma agência em até 2 s, mesmo com várias réplicas da API; eventos têm id sequencial persistido e devem ser recuperáveis após reconexão (8.2). Nenhum evento pode ser publicado para uma mudança que sofreu rollback (seção 9).

## Decisão
- Cada mudança grava, na mesma transação, uma linha em `eventos` (padrão outbox), com `id BIGSERIAL`.
- A emissão de eventos é serializada com `pg_advisory_xact_lock` até o commit, para que os ids fiquem visíveis em ordem e a leitura por "id maior que o último" nunca pule eventos.
- `GET /eventos` usa SSE: cada conexão consulta a tabela a cada 0,5 s, filtrando pela agência do usuário.
- Reconexão via `Last-Event-ID`; primeira conexão começa no último id existente.
- Ping a cada 15 s; `--timeout-graceful-shutdown` limita a espera no desligamento.
- O token vai no `Authorization`, como nas outras rotas, ou na query string (`token`), pois o `EventSource` do navegador não envia cabeçalhos. Se vierem os dois, vale o cabeçalho.

## Consequências
- Funciona com qualquer número de réplicas, sem broker.
- Latência máxima de ~0,5 s; uma consulta leve por conexão a cada 0,5 s.
- Limitações: o token só é validado na conexão, e sua expiração exige que o cliente renove e reconecte.

## Front
- Um EventSource por sessão, aberto pelo layout e fechado no logout.
- Queda de rede: o navegador reconecta sozinho e envia Last-Event-ID.
- Token vencido: o servidor responde 401, o navegador desiste; o front renova o token e abre uma conexão nova com last_event_id na URL, com recuo exponencial (2 s a 30 s) se a API estiver fora.
- O evento traz status, versão e reserva: a fila atualiza a linha no lugar, sem buscar o detalhe (que audita CPF_VISUALIZADO). Itens novos aparecem como "N propostas novas", sem empurrar a tabela.