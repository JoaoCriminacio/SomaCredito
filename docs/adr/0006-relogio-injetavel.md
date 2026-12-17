# 0006 – Relógio injetável persistido no banco

## Contexto
A avaliação define a data/hora do sistema via `PUT /admin/relogio`, e toda regra que dependa de "agora" deve usá-la, na API (com réplicas) e no worker.

## Decisão
- O relógio fica numa tabela de linha única (`relogio.agora`); nulo significa hora real.
- Só é lido/alterado com `APP_ENV=avaliacao`; fora disso a rota responde 404 e some do OpenAPI.
- O corpo só aceita `data_hora` (nulo volta à hora real). Campo desconhecido dá 422, para um nome errado não soltar o relógio sem aviso.
- O relógio fixado não avança: cada chamada define o instante exato a testar.
- A rota não exige autenticação, pois só existe no ambiente de avaliação.
- Exceção: tokens JWT usam a hora real (ADR 0005).

## Consequências
- Todas as réplicas e o worker enxergam a mesma hora.
- Uma leitura extra no banco quando a regra precisa da data atual (custo desprezível).