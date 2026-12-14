# 0004 – Contagem de meses completos de associação

## Contexto
O score (5.2) usa os "meses completos entre a data de associação e a data de referência". O documento não define o caso de associação em dias que não existem em todos os meses (ex.: 31/01 com referência em 28/02).

## Decisão
meses = (ano_ref − ano_assoc) × 12 + (mês_ref − mês_assoc), subtraindo 1 se dia_ref < dia_assoc. Resultado negativo (referência anterior à associação) vale 0. Assim, associação em 31/01 tem 0 meses em 28/02, 1 mês a partir de 01/03 e 2 meses em 31/03.

## Consequências
- Critério conservador: nunca conta um mês a mais, portanto nunca infla o score.
- Coberto por `test_meses_completos` em `tests/unit/test_score.py`.