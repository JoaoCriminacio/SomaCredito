# 0002 – Dinheiro em Decimal e arredondamento por etapa

## Contexto
Os vetores da seção 5.11 precisam ser reproduzidos centavo a centavo, e o uso de ponto flutuante para dinheiro é eliminatório. A regra exige ROUND_HALF_UP com 2 casas aplicado em cada etapa, nunca apenas no final.

## Decisão
- Todo valor monetário e toda taxa são `decimal.Decimal`, sempre criados a partir de string (`Decimal("0.015")`, nunca `Decimal(0.015)`).
- Uma única função `arredondar()` em `app/domain/dinheiro.py`, chamada em cada etapa: PMT, juros de cada parcela, IOF fixo, IOF por prazo e juros pró-rata da liquidação.
- O comprometimento de renda usa a mesma função com 4 casas e é arredondado antes da comparação com o limite de 0,3500.
- No banco, colunas `NUMERIC`; na API, valores trafegam como string (`"916.80"`).

## Consequências
- Os vetores 1 a 5 são reproduzidos exatamente (cobertos em `tests/unit/`).
- Todo novo cálculo monetário precisa passar por `arredondar()`.