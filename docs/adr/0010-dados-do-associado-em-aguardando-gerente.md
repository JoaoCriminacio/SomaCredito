# 0010 – Dados do associado alterados em AGUARDANDO_GERENTE (5.12 #2)

## Contexto
Entre a primeira e a segunda aprovação, a renda ou a restrição do associado podem mudar.

## Decisão
- A aprovação não recalcula score, taxa, comprometimento nem alçada: o gerente aprova com os dados gravados na submissão, que foram os analisados na primeira etapa.
- A reavaliação com dados atuais acontece apenas por pendência + reenvio, que recalcula tudo e descarta as aprovações anteriores.
- No reenvio não há aprovação automática: se o recálculo resultar em AUTOMATICA, a proposta segue em análise com alçada simples (a 5.8 define o destino do reenvio como EM_ANALISE).

## Consequências
- Trilha de auditoria coerente: cada aprovação refere-se a um mesmo conjunto de dados.