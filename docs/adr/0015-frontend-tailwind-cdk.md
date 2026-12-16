# 0015 – Frontend: Angular + Tailwind + Angular CDK

## Contexto
O frontend precisa ser acessível, responsivo e subir num clone limpo sem nenhum passo manual. A primeira opção foi o PrimeNG, mas a versão atual exige chave de licença e mostra um aviso na tela sem ela, o que quebraria a avaliação a partir do clone.

## Decisão
Tailwind CSS para o visual e Angular CDK (oficial do Angular) para o comportamento: Dialog com foco preso e devolvido, overlay e utilitários de acessibilidade.

## Consequências
- Sem dependência de licença; todo o visual é nosso, em classes utilitárias.
- Componentes como tabela e modal são escritos por nós, com o CDK cuidando de foco e teclado.
- Mais marcação nos templates do que com uma biblioteca pronta.