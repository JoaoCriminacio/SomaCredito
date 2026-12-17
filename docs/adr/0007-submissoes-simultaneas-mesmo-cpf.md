# 0007 – Submissões simultâneas para o mesmo CPF (5.12 #4)

## Contexto
Duas propostas do mesmo associado submetidas ao mesmo tempo podem, juntas, ultrapassar o limite de comprometimento, embora cada uma isoladamente passe.

## Decisão
- A submissão trava a linha do associado (`SELECT ... FOR UPDATE`): submissões do mesmo CPF são serializadas.
- Na submissão e no reenvio, o comprometimento considera as parcelas de contratos ATIVOS e das propostas do associado em EM_ANALISE, AGUARDANDO_GERENTE, PENDENTE_DOCUMENTACAO e APROVADA (exceto a própria).
- A simulação considera só os contratos ATIVOS. Ela não reserva limite, então o resultado não deve variar com propostas que ainda podem ser reprovadas, canceladas ou expirar.

## Consequências
- A segunda submissão enxerga a primeira e é reprovada com COMPROMETIMENTO_RENDA se o total passar de 35%.
- Uma simulação aprovável pode virar reprovação na submissão, se o associado tiver outra proposta em andamento. A decisão que vale é a da submissão.