# Soma Crédito

Sistema de propostas de crédito para agências: simulação, análise com alçadas e reserva, contratação, pagamento de parcelas e liquidação antecipada, com atualização da fila em tempo real.

**Stack:** Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic · PostgreSQL 16 · Angular (TypeScript strict) + Tailwind + Angular CDK · nginx · Docker Compose.

## Pré-requisitos

- Docker com Docker Compose v2 (`docker compose version`).
- Porta 8080 livre no host (é a única porta exposta).

## Como rodar

```bash
cp .env.example .env
docker compose up --build -d
```

- Aplicação: http://localhost:8080
- Documentação da API (Swagger): http://localhost:8080/api/docs

Na primeira subida, o serviço `migrate` aplica as migrations e carrega o seed (usuários, associados do Anexo A e feriados) antes de a API e o worker subirem.

### Usuários de teste

Senha de todos: o valor de `SEED_SENHA_INICIAL` no `.env`.

| Login                      | Perfil   | Agência | Uso principal                               |
|----------------------------|----------|---------|---------------------------------------------|
| `operador1`, `operador2`   | OPERADOR | 073701  | simular, criar, submeter, contratar, pagar  |
| `analista1`, `analista2`   | ANALISTA | 073701  | reservar e decidir (1ª alçada)              |
| `gerente1`, `gerente2`     | GERENTE  | 073701  | 2ª alçada, cancelar propostas da agência    |
| `operador.outra`           | OPERADOR | 073702  | testar o isolamento entre agências          |
| `admin`                    | ADMIN    | —       | feriados e auditoria                        |

O refresh token fica no `sessionStorage`, que é separado por aba: dá para abrir duas abas com usuários diferentes no mesmo navegador.

### Relógio de avaliação

Com `APP_ENV=avaliacao`, o relógio do sistema pode ser fixado para reproduzir os vetores da seção 5.11:

```
PUT /api/v1/admin/relogio   {"data_hora": "2027-03-01T10:00:00-03:00"}
```

Fixado, o relógio não anda. Datas de liberação, vencimentos, expiração e reservas passam a usar esse instante. Para voltar à hora real, envie `{"data_hora": null}`.

## Testes

```bash
docker compose -f docker-compose.yml -f docker-compose.test.yml run --rm tests
```

Roda primeiro os testes do frontend (Vitest) e, se passarem, os do backend (pytest) contra um PostgreSQL próprio em memória (`tmpfs`). Os dois estágios imprimem o relatório de cobertura no fim da saída (`pytest-cov` com `term-missing` no back, Vitest com `@vitest/coverage-v8` no front). Para ver a saída do front, inclusive a cobertura:

```bash
docker compose -f docker-compose.yml -f docker-compose.test.yml logs tests-front
```

Cobertura principal:

- **Domínio (unitários):** os vetores de referência da seção 5.11, limites de valor e prazo, meses completos de associação, faixas, IOF, cronograma com arredondamento por etapa, calendário de dias úteis, liquidação e a máquina de estados completa.
- **Integração (API + banco):** autenticação e rotação de refresh, fluxo completo até a liquidação, alçadas e segregação de funções, reserva (423), versão (409), idempotência, expiração pelo worker, auditoria append-only, feriados, consulta de auditoria sem CPF aberto e concorrência (duas decisões simultâneas sobre a mesma proposta).
- **Frontend:** respostas fora de ordem no simulador, 409 sem perder o motivo digitado e renovação única de token com duas requisições simultâneas.

## Arquitetura

```
navegador ──▶ nginx (web, :8080) ──┬──▶ arquivos do Angular
                                   └──▶ /api ──▶ api (FastAPI) ──▶ PostgreSQL
                                                      ▲
                                  worker (expiração) ─┘
```

**Backend:** camadas com dependência num só sentido.

- `domain/`: regras puras (dinheiro, score, cronograma, IOF, alçadas, estados, calendário, liquidação). Sem banco, sem framework, sem relógio: a data de referência é sempre parâmetro.
- `application/`: casos de uso. Transação, travas, auditoria e eventos.
- `api/`: rotas, schemas e tradução de erros de domínio para HTTP.
- `infra/`: banco, modelos e logs.

**Frontend:** `core/` (autenticação, erros, avisos, tempo real), `shared/` (máscaras, formatação, componentes reaproveitados) e `pages/` (uma pasta por tela).

## Massa de 1.000 propostas

```bash
docker compose exec api python -m app.seed_massa
```

Gera 1.000 propostas em estados variados, distribuídas em pelo menos 3 agências, com operadores próprios por agência (`massa.<agencia>`) e 20 associados fictícios próprios, para não consumir o limite de comprometimento da Ana, do Bruno e da Carla. As propostas em andamento são dos últimos 5 dias, para não expirarem logo após a carga. Os valores vêm do mesmo cálculo de domínio da simulação (gerador com semente fixa, resultado reproduzível). Pode ser executado mais de uma vez sem duplicar os dados.

## Desempenho

Requisito: listagem filtrada com p95 < 300 ms com a massa carregada, sem carga concorrente. Medição (200 chamadas sequenciais à fila filtrada, passando pelo nginx, após 20 de aquecimento):

```bash
TOKEN=$(curl -s -X POST localhost:8080/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d "{\"login\":\"analista1\",\"senha\":\"$(grep '^SEED_SENHA_INICIAL=' .env | cut -d= -f2-)\"}" \
  | sed -E 's/.*"access_token":"([^"]+)".*/\1/')

for i in $(seq 200); do
  curl -s -o /dev/null -w '%{time_total}\n' -H "Authorization: Bearer $TOKEN" \
    'localhost:8080/api/v1/propostas?status=EM_ANALISE&faixa=A'
done | sort -n | awk '{t[NR]=$1} END {printf "p95: %.0f ms\n", t[int(NR*0.95)]*1000}'
```

Resultado medido:

| Consulta                            | p50    | p95     |
| ----------------------------------- | ------ | ------- |
| `?status=EM_ANALISE&faixa=A`        | 7,5 ms | 8,5 ms  |
| `?status=REPROVADA`                 | 8,4 ms | 11,2 ms |
| sem filtro (ordenação padrão)       | 8,3 ms | 9,2 ms  |

O índice `propostas_fila_idx (codigo_agencia, status, criado_em, id)` atende o filtro por agência e status e a ordenação padrão (`criado_em DESC, id DESC`, lida de trás para frente) com paginação por cursor. O `EXPLAIN ANALYZE` da fila filtrada mostra `Index Scan using propostas_fila_idx` sem nó de `Sort`, em menos de 0,1 ms no banco; o restante do tempo é HTTP, autenticação e serialização.

## Decisões

As decisões estão em `docs/adr/`. Os cinco pontos em aberto da seção 5.12:

| Ponto em aberto                                         | ADR  |
|---------------------------------------------------------|------|
| Contagem de meses completos de associação               | 0004 |
| Submissões simultâneas para o mesmo CPF                 | 0007 |
| Mudança nos dados do associado em AGUARDANDO_GERENTE    | 0010 |
| Feriado cadastrado depois de propostas já calculadas    | 0013 |
| Liquidação em dia não útil                              | 0014 |

Demais: 0001 stack · 0002 dinheiro em Decimal · 0003 domínio puro e relógio injetável · 0005 autenticação · 0006 relógio de avaliação · 0008 identificadores · 0009 reserva · 0011 tempo real · 0012 worker de expiração · 0015 frontend · 0016 tokens no frontend.

## Segurança e LGPD

- **CPF:** mascarado na fila e nos eventos de tempo real. Completo só no detalhe, e cada visualização gera `CPF_VISUALIZADO` na auditoria. A auditoria grava o CPF já mascarado. No front, o filtro por CPF não vai para a URL.
- **Logs:** JSON, uma linha por requisição, com `request_id` (o mesmo do nginx e o "protocolo" mostrado ao usuário). Qualquer CPF é mascarado na linha final, e os parâmetros `cpf` e `token` são omitidos. O nginx registra o caminho sem a query string.
- **Autenticação:** JWT de 15 minutos em memória. Refresh opaco, guardado como hash e rotacionado a cada uso.
- **Auditoria:** append-only, com trigger que bloqueia UPDATE e DELETE.
- **CORS:** restrito às origens de `CORS_ORIGINS`.
- **Concorrência:** `If-Match` com a versão da proposta (409), reserva de 10 minutos para a decisão (423), `SELECT ... FOR UPDATE` nas ações e `Idempotency-Key` na contratação e nos pagamentos.

## Limitações conhecidas

- O refresh token no `sessionStorage` é legível por um eventual XSS. Cookie `HttpOnly` seria mais seguro, mas exige proteção contra CSRF.
- O tempo real consulta a tabela de eventos a cada 0,5 s por conexão. Atende a escala do teste; com muitas conexões, o próximo passo seria `LISTEN/NOTIFY` do PostgreSQL.
- O filtro por CPF da fila vai na query da chamada à API. Ele é omitido dos logs, mas um `POST /propostas/busca` evitaria o CPF na URL de vez.
- Com o relógio fixado, as reservas não expiram sozinhas (o tempo não anda). A tela consulta o servidor quando a contagem zera.
- A paginação por cursor só avança. Voltar uma página usa o histórico do navegador (cada página é uma URL).
- Score, faixa e parcelas são calculados na submissão, não no rascunho: o rascunho mostra "calculados ao submeter".

## Uso de IA

Usei IA durante todo o projeto, e descrevo aqui como.

**Claude (app), como mentor.** Desenvolvi o projeto em diálogo com o Claude, etapa por etapa: discutimos a arquitetura, a leitura das regras da especificação, as decisões registradas nos ADRs e os trade-offs de cada escolha. A partir das etapas de backend, ele também escreveu boa parte do código de cada etapa (rotas, casos de uso, testes e telas). Eu revisei, adaptei aos nomes e estruturas que já existiam no projeto, integrei e testei cada parte antes de seguir.

**Claude Code.** Usei para investigar e corrigir bugs pontuais durante o desenvolvimento.

**O que é meu.** As decisões de produto e de arquitetura foram tomadas por mim, com base nas explicações e alternativas discutidas. Cada etapa só foi adiante depois de rodar a suíte de testes e conferir o comportamento na tela. Estou preparado para explicar e alterar qualquer parte do código sem IA.

## Estrutura do repositório

```
backend/    app/{domain,application,api,infra}, worker/, migrations/, tests/
frontend/   src/app/{core,shared,pages}
docs/adr/   decisões de arquitetura
docker-compose.yml, docker-compose.test.yml, .env.example
```