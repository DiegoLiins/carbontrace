from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

from app.schemas.base import ORMModel
from app.schemas.usuarios import UsuarioResumo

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
    codigo: str
    motivo: str
    id_historico: int | None = None
    id_transacao: int | None = None
    esperado: str | None = None
    encontrado: str | None = None
    campos: list[str] = []


class EventoLedger(BaseModel):
    id_historico: int
    id_transacao: int
    tipo: str | None = None
    id_usuario: int | None = None
    id_auditor: int | None = None
    data_transacao: str | None = None
    registrado_em: datetime
    hash_anterior: str | None = None
    hash_atual: str
    integro: bool
    codigos: list[str]


class VerificacaoOut(BaseModel):
    integro: bool
    algoritmo: str
    total_registros: int
    registros_integros: int
    transacoes_concluidas: int
    primeira_quebra: int | None = None
    resumo: dict[str, int]
    divergencias: list[Divergencia]
    eventos: list[EventoLedger]
    executado_em: datetime
    id_log: int | None = None


class VerificacaoTransacaoOut(BaseModel):
    id_transacao: int
    registrado: bool
    integro: bool
    hash_atual: str | None = None
    motivos: list[str]
    codigos: list[str] = []


class AuditoriaLedgerOut(ORMModel):
    id_log: int
    data_hora: datetime
    usuario: UsuarioResumo | None = None
    detalhes: dict[str, Any] | None = None


class LogOut(ORMModel):
    id_log: int
    id_usuario: int | None = None
    acao: str
    entidade: str
    id_registro_afetado: str | None = None
    detalhes: dict[str, Any] | list | None = None
    data_hora: datetime
    endereco_ip: str | None = None
