# 0014 – Simulação de liquidação em dia não útil (5.12 #3)

## Contexto
A simulação de liquidação antecipada pode ser pedida para um sábado, domingo ou feriado.

## Decisão
- A simulação é calculada normalmente para a data informada.
- A resposta inclui `dia_util: false` para deixar explícito que a data não é útil.
- A liquidação efetiva (`POST`) usa sempre a data atual do sistema.

## Motivação
- Os juros pró-rata são em dias corridos (5.10): a natureza do dia não altera a fórmula.
- Mover a data para o próximo dia útil mudaria o valor sem o operador pedir, o que tornaria a simulação imprevisível.

## Consequências
- Coberto por teste que simula a liquidação do Vetor 1 num sábado e confere o cálculo na data pedida.