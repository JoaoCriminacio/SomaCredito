# 0008 – Identificadores: UUID nas entidades, sequência em auditoria e eventos

## Contexto
O sistema expõe recursos por ID na URL (`/propostas/{id}`, `/contratos/{id}`) e exige que recursos de outra agência respondam 404 sem revelar sua existência (7.1). Ao mesmo tempo, a seção 8.2 exige que os eventos tenham "identificador sequencial persistido", para que o cliente recupere eventos perdidos após reconectar (`Last-Event-ID`). A auditoria precisa registrar a ordem exata das ações.

## Decisão
- **Entidades** (`usuarios`, `associados`, `propostas`, `sessoes`, `aprovacoes`, `pendencias`, `contratos`, `pagamentos`): `UUID` gerado pelo banco (`gen_random_uuid()`).
- **`auditoria` e `eventos`**: `BIGSERIAL` (inteiro de 8 bytes, crescente).
- Tabelas com chave natural mantêm a própria chave: `feriados` (a data), parcelas (`proposta_id`/`contrato_id` + `numero`), `idempotencia` (chave + usuário + rota) e `relogio` (linha única, `id = 1`).

## Motivação
- **UUID não é enumerável:** com IDs sequenciais, um usuário poderia testar `/propostas/1`, `/propostas/2`... e mapear o volume de propostas de outras agências. Com UUID, os IDs não podem ser adivinhados, o que completa a regra de "não revelar existência".
- **Sequência dá ordem:** o SSE entrega "tudo com `id` maior que o último recebido"; isso só funciona com um identificador crescente. Na auditoria, o `id` desempata ações registradas no mesmo instante.
- **BIG, e não SERIAL:** auditoria e eventos recebem uma linha a cada ação e nunca são apagados (auditoria é append-only). O `SERIAL` (≈ 2,1 bilhões) se esgotaria em produção; o `BIGSERIAL` (≈ 9,2 × 10¹⁸) não, com custo desprezível.
- Os IDs de auditoria e eventos nunca são expostos como recurso em URL (eventos são filtrados por agência; auditoria é restrita ao ADMIN), portanto a enumeração não é um risco ali.

## Consequências
- Dois padrões de identificador no schema, cada um justificado pelo uso.
- IDs sequenciais não garantem visibilidade em ordem sob transações concorrentes; por isso a emissão de eventos é serializada com `pg_advisory_xact_lock`, evitando que o SSE pule eventos.