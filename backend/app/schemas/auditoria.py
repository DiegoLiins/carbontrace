from datetime import datetime

from pydantic import BaseModel

from app.schemas.base import ORMModel
from app.schemas.usuarios import UsuarioResumo


class Divergencia(BaseModel):
    registro_id: int
    entidade: str
    entidade_id: int
    motivo: str


class AuditoriaOut(ORMModel):
    id: int
    total_registros: int
    registros_integros: int
    divergencias: int
    integro: bool
    detalhes: list[Divergencia] | None = None
    criado_em: datetime
    executor: UsuarioResumo


class VerificacaoRegistroOut(BaseModel):
    entidade: str
    entidade_id: int
    hash_armazenado: str
    hash_recalculado: str
    encadeamento_ok: bool
    integro: bool


class PaginaOut(BaseModel):
    total: int
    itens: list
