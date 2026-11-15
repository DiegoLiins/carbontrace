from datetime import date, datetime, timezone
from enum import Enum

__all__ = [
    "agora_utc", "hoje_utc", "Perfil", "StatusEmpresa", "StatusCertificadora", "StatusProjeto",
    "StatusMonitoramento", "TipoRegistroEmissao", "OrigemCredito", "StatusCredito", "StatusOferta",
    "TipoTransacao", "StatusTransacao", "ResultadoAuditoria",
]


def agora_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


def hoje_utc() -> date:
    return agora_utc().date()


class Perfil(str, Enum):
    ADMINISTRADOR = "ADMINISTRADOR"
    VENDEDOR = "VENDEDOR"
    COMPRADOR = "COMPRADOR"
    AUDITOR = "AUDITOR"
    CERTIFICADORA = "CERTIFICADORA"


class StatusEmpresa(str, Enum):
    PENDENTE = "PENDENTE"
    ATIVA = "ATIVA"
    INATIVA = "INATIVA"


class StatusCertificadora(str, Enum):
    ATIVA = "ATIVA"
    INATIVA = "INATIVA"


class StatusProjeto(str, Enum):
    EM_ANALISE = "EM_ANALISE"
    AGUARDANDO_CERTIFICACAO = "AGUARDANDO_CERTIFICACAO"
    APROVADO = "APROVADO"
    REJEITADO = "REJEITADO"
    SUSPENSO = "SUSPENSO"


class StatusMonitoramento(str, Enum):
    EM_ANDAMENTO = "EM_ANDAMENTO"
    CONCLUIDO = "CONCLUIDO"
    APROVADO = "APROVADO"
    REPROVADO = "REPROVADO"


class TipoRegistroEmissao(str, Enum):
    EMISSAO = "EMISSAO"
    REDUCAO = "REDUCAO"
    REMOCAO = "REMOCAO"


class OrigemCredito(str, Enum):
    APROVACAO_PROJETO = "APROVACAO_PROJETO"
    MONITORAMENTO = "MONITORAMENTO"


class StatusCredito(str, Enum):
    DISPONIVEL = "DISPONIVEL"
    RESERVADO = "RESERVADO"
    VENDIDO = "VENDIDO"
    CANCELADO = "CANCELADO"


class StatusOferta(str, Enum):
    ATIVA = "ATIVA"
    ENCERRADA = "ENCERRADA"
    CANCELADA = "CANCELADA"


class TipoTransacao(str, Enum):
    COMPRA_VENDA = "COMPRA_VENDA"
    TRANSFERENCIA = "TRANSFERENCIA"


class StatusTransacao(str, Enum):
    PENDENTE = "PENDENTE"
    CONCLUIDA = "CONCLUIDA"
    CANCELADA = "CANCELADA"


class ResultadoAuditoria(str, Enum):
    PENDENTE = "PENDENTE"
    APROVADA = "APROVADA"
    REPROVADA = "REPROVADA"
