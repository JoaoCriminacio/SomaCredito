class ErroDominio(Exception):
    def __init__(self, codigo: str, mensagem: str, detalhes: list[dict] | None = None):
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.detalhes = detalhes or []
