# 0009 – Reserva que expira durante a aprovação (5.12 #5)

## Contexto
A reserva dura 10 minutos. Uma aprovação pode começar com a reserva válida e terminar após o prazo.

## Decisão
- A validade da reserva é verificada uma única vez, dentro da transação da ação, com a proposta travada (`SELECT ... FOR UPDATE`) e com o instante do relógio do sistema lido naquele momento.
- Se a reserva era válida nesse instante, a ação conclui; caso contrário, 423 PROPOSTA_RESERVADA.
- Sem reserva nenhuma, a resposta também é 423, com titular nulo (a especificação só define o caso "reservada por outro").
- Ao concluir a ação, a reserva é liberada.

## Consequências
- Nenhum outro usuário consegue reservar a proposta durante a ação, pois a linha está travada.
- Comportamento determinístico e testável com o relógio injetável.