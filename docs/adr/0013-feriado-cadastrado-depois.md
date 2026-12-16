# 0013 – Feriado cadastrado ou removido após o cálculo de prazos (5.12 #1)

## Contexto
Um feriado pode ser cadastrado (ou removido) depois que já existem propostas em análise ou pendentes cujo prazo de expiração inclui aquela data, ou propostas aprovadas aguardando contratação.

## Decisão
- O prazo de expiração é calculado e gravado (`expira_em`) na submissão, no reenvio ou na pendência, com a tabela de feriados vigente naquele momento. Alterações posteriores na tabela **não** recalculam prazos já gravados.
- A data de liberação do contrato é calculada **no momento da contratação**, com a tabela vigente naquele instante.

## Motivação
- O prazo já foi comunicado ao operador e ao associado; mudá-lo retroativamente geraria propostas que "expiram antes" ou "ressuscitam" sem nenhuma ação sobre elas.
- A liberação é um fato do dia da contratação: deve refletir o calendário vigente nesse dia.

## Consequências
- Cálculo simples e previsível; nenhum job de recálculo.