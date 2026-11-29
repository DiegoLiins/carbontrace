"""Erros de domínio. Os serviços lançam estes erros; um handler global os converte em HTTP.

Corpo da resposta: {"detail": "<mensagem>", "codigo": "<CODIGO_ESTAVEL>"}.
"""


class ErroAplicacao(Exception):
    status_code = 400
    codigo = "ERRO"

    def __init__(self, mensagem: str, codigo: str | None = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        if codigo:
            self.codigo = codigo


class RegraViolada(ErroAplicacao):
    status_code = 400
    codigo = "REGRA_VIOLADA"


class NaoAutenticado(ErroAplicacao):
    status_code = 401
    codigo = "NAO_AUTENTICADO"


class AcessoNegado(ErroAplicacao):
    status_code = 403
    codigo = "ACESSO_NEGADO"


class NaoEncontrado(ErroAplicacao):
    status_code = 404
    codigo = "NAO_ENCONTRADO"


class Conflito(ErroAplicacao):
    status_code = 409
    codigo = "CONFLITO"


class LimiteExcedido(ErroAplicacao):
    status_code = 429
    codigo = "LIMITE_EXCEDIDO"
