from datetime import datetime, timezone
from enum import Enum


def agora_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


class Perfil(str, Enum):
    ADMIN = "ADMIN"
    VENDEDOR = "VENDEDOR"
    COMPRADOR = "COMPRADOR"
    AUDITOR = "AUDITOR"


class TipoProjeto(str, Enum):
    REFLORESTAMENTO = "REFLORESTAMENTO"
    ENERGIA_RENOVAVEL = "ENERGIA_RENOVAVEL"
    EFICIENCIA_ENERGETICA = "EFICIENCIA_ENERGETICA"
    CONSERVACAO_FLORESTAL = "CONSERVACAO_FLORESTAL"
    AGRICULTURA = "AGRICULTURA"
    RESIDUOS = "RESIDUOS"
    OUTRO = "OUTRO"


class StatusProjeto(str, Enum):
    ATIVO = "ATIVO"
    INATIVO = "INATIVO"


class StatusCredito(str, Enum):
    PENDENTE = "PENDENTE"
    VALIDADO = "VALIDADO"
    REJEITADO = "REJEITADO"
    VENDIDO = "VENDIDO"


class ResultadoValidacao(str, Enum):
    APROVADO = "APROVADO"
    REJEITADO = "REJEITADO"
