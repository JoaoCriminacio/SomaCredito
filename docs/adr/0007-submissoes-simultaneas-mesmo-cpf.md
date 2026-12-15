# 0007 – Submissões simultâneas para o mesmo CPF (5.12 #4)

## Contexto
Duas propostas do mesmo associado submetidas ao mesmo tempo podem, juntas, ultrapassar o limite de comprometimento, embora cada uma isoladamente passe.

## Decisão
- A submissão trava a linha do associado (`SELECT ... FOR UPDATE`): submissões do mesmo CPF são serializadas.
- O comprometimento considera as parcelas de contratos ATIVOS e das propostas do associado em EM_ANALISE, AGUARDANDO_GERENTE, PENDENTE_DOCUMENTACAO e APROVADA (exceto a própria).
- A simulação usa a mesma regra, para manter simulação e submissão consistentes.

## Consequências
- A segunda submissão enxerga a primeira e é reprovada com COMPROMETIMENTO_RENDA se o total passar de 35%.