from app.domain.erros import ErroDominio

RASCUNHO = "RASCUNHO"
EM_ANALISE = "EM_ANALISE"
AGUARDANDO_GERENTE = "AGUARDANDO_GERENTE"
PENDENTE_DOCUMENTACAO = "PENDENTE_DOCUMENTACAO"
APROVADA = "APROVADA"
REPROVADA = "REPROVADA"
CANCELADA = "CANCELADA"
EXPIRADA = "EXPIRADA"
CONTRATADA = "CONTRATADA"

TODOS_OS_STATUS = frozenset(
    {
        RASCUNHO,
        EM_ANALISE,
        AGUARDANDO_GERENTE,
        PENDENTE_DOCUMENTACAO,
        APROVADA,
        REPROVADA,
        CANCELADA,
        EXPIRADA,
        CONTRATADA,
    }
)

ESTADOS_FINAIS = frozenset({REPROVADA, CANCELADA, EXPIRADA, CONTRATADA})
ESTADOS_QUE_EXPIRAM = frozenset(
    {EM_ANALISE, AGUARDANDO_GERENTE, PENDENTE_DOCUMENTACAO, APROVADA}
)
ESTADOS_RESERVAVEIS = frozenset({EM_ANALISE, AGUARDANDO_GERENTE})

TRANSICOES: frozenset[tuple[str, str, str]] = frozenset(
    {
        (RASCUNHO, "submeter", EM_ANALISE),
        (RASCUNHO, "submeter", APROVADA),
        (RASCUNHO, "submeter", REPROVADA),
        (EM_ANALISE, "aprovar", APROVADA),
        (EM_ANALISE, "aprovar", AGUARDANDO_GERENTE),
        (AGUARDANDO_GERENTE, "aprovar", APROVADA),
        (EM_ANALISE, "reprovar", REPROVADA),
        (AGUARDANDO_GERENTE, "reprovar", REPROVADA),
        (EM_ANALISE, "pendenciar", PENDENTE_DOCUMENTACAO),
        (PENDENTE_DOCUMENTACAO, "reenviar", EM_ANALISE),
        (PENDENTE_DOCUMENTACAO, "reenviar", REPROVADA),
        (PENDENTE_DOCUMENTACAO, "exceder_pendencias", REPROVADA),
        (APROVADA, "contratar", CONTRATADA),
        (RASCUNHO, "cancelar", CANCELADA),
        (EM_ANALISE, "cancelar", CANCELADA),
        (PENDENTE_DOCUMENTACAO, "cancelar", CANCELADA),
        (APROVADA, "cancelar", CANCELADA),
        (EM_ANALISE, "expirar", EXPIRADA),
        (AGUARDANDO_GERENTE, "expirar", EXPIRADA),
        (PENDENTE_DOCUMENTACAO, "expirar", EXPIRADA),
        (APROVADA, "expirar", EXPIRADA),
    }
)

ORIGENS_POR_ACAO: dict[str, frozenset[str]] = {}
for _origem, _acao, _ in TRANSICOES:
    ORIGENS_POR_ACAO[_acao] = ORIGENS_POR_ACAO.get(_acao, frozenset()) | {_origem}


def validar_transicao(status: str, acao: str) -> None:
    origens = ORIGENS_POR_ACAO.get(acao)
    if origens is None:
        raise ValueError(f"ação desconhecida: {acao}")
    if status not in origens:
        raise ErroDominio(
            "TRANSICAO_INVALIDA",
            f"Não é possível {acao} uma proposta no status {status}.",
            [{"campo": None, "valor": status}],
        )


def garantir_destino(origem: str, acao: str, destino: str) -> None:
    if (origem, acao, destino) not in TRANSICOES:
        raise ValueError(f"transição não prevista: {origem} --{acao}--> {destino}")
