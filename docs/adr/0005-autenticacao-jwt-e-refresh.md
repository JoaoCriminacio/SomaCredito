# 0005 – Autenticação: JWT de acesso e refresh opaco com rotação

## Contexto
O teste exige JWT com expiração curta, refresh com rotação e logout que invalida a sessão.

## Decisão
- Access token JWT (HS256), 15 minutos, com `sub`, `perfil`, `agencia` e `sid`.
- Refresh token opaco (aleatório), guardado apenas como hash SHA-256 na tabela `sessoes`.
- Cada refresh revoga a sessão anterior e cria uma nova (rotação), com `SELECT ... FOR UPDATE`.
- Logout revoga a sessão; o `sid` permite rejeitar access tokens de sessões revogadas.
- Tokens usam a hora real, não o relógio injetável: a validade é conferida pela biblioteca contra a hora real.

## Consequências
- Vazamento do banco não expõe refresh tokens.
- Cada requisição autenticada faz uma leitura da sessão (custo aceitável em troca de logout imediato).