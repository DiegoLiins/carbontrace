from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

from app.schemas.base import ORMModel

T = TypeVar("T")


class PaginaOut(BaseModel, Generic[T]):
    itens: list[T]
    total: int
    pagina: int
    tamanho: int


class LedgerOut(ORMModel):
    id_historico: int
    id_transacao: int
    hash_anterior: str | None = None
    hash_atual: str
    dados_registro: dict[str, Any]
    registrado_em: datetime


class Divergencia(BaseModel):
    id_historico: int | None = None
    id_transacao: int | None = None
    motivo: str


class VerificacaoOut(BaseModel):
    integro: bool
    total_registros: int
    registros_integros: int
    divergencias: list[Divergencia]
    executado_em: datetime


class VerificacaoTransacaoOut(BaseModel):
    id_transacao: int
    registrado: bool
    integro: bool
    hash_atual: str | None = None
    motivos: list[str]


class LogOut(ORMModel):
    id_log: int
    id_usuario: int | None = None
    acao: str
    entidade: str
    id_registro_afetado: str | None = None
    detalhes: dict[str, Any] | list | None = None
    data_hora: datetime
    endereco_ip: str | None = None
