from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models import (
    StatusProjeto,
    TipoProjeto,
)
from app.schemas.base import ORMModel, nao_nulo
from app.schemas.usuarios import UsuarioResumo


class ProjetoBase(BaseModel):
    nome: str = Field(min_length=3, max_length=160)
    descricao: str | None = Field(default=None, max_length=5000)
    tipo: TipoProjeto
    localizacao: str = Field(min_length=2, max_length=160)
    metodologia: str | None = Field(default=None, max_length=120)
    area_hectares: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class ProjetoCriacao(ProjetoBase):
    pass


class ProjetoAtualizacao(BaseModel):
    nome: str | None = Field(default=None, min_length=3, max_length=160)
    descricao: str | None = Field(default=None, max_length=5000)
    tipo: TipoProjeto | None = None
    localizacao: str | None = Field(default=None, min_length=2, max_length=160)
    metodologia: str | None = Field(default=None, max_length=120)
    area_hectares: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    status: StatusProjeto | None = None

    _sem_nulos = field_validator("nome", "tipo", "localizacao", "status")(nao_nulo)


class ProjetoOut(ORMModel):
    id: int
    nome: str
    descricao: str | None
    tipo: TipoProjeto
    localizacao: str
    metodologia: str | None
    area_hectares: Decimal | None
    status: StatusProjeto
    proprietario: UsuarioResumo
    criado_em: datetime | None = None
    atualizado_em: datetime | None = None
