# 0016 – Onde o front guarda os tokens

## Contexto
O access token (JWT, 15 min) vai em toda requisição. O refresh token (opaco, 7 dias, rotacionado a cada uso) precisa sobreviver a um F5. Guardar tokens em localStorage expõe os dois a qualquer XSS e mantém a sessão entre abas e reinícios do navegador.

## Decisão
- Access token só em memória (some ao recarregar e expira em 15 min).
- Refresh token no sessionStorage: sobrevive ao F5, morre ao fechar a aba e é separado por aba (dá para testar dois usuários no mesmo navegador).
- Renovação única: requisições que recebem 401 ao mesmo tempo esperam o mesmo POST /auth/refresh (shareReplay), pois o refresh é rotacionado e um segundo uso derrubaria a sessão.

## Consequências
- Um XSS ainda leria o refresh no sessionStorage. A alternativa mais segura, cookie HttpOnly, exige proteção contra CSRF no back e ficou fora do escopo.
- Fechar a aba encerra a sessão naquela aba.