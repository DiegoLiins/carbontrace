from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models import (
    ResultadoValidacao,
    StatusCredito,
    TipoProjeto,
)
from app.schemas.base import ORMModel
from app.schemas.usuarios import UsuarioResumo


class CreditoGeracao(BaseModel):
    projeto_id: int = Field(gt=0)
    ano_referencia: int = Field(ge=2000, le=2100)
    toneladas_co2: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class CreditoOferta(BaseModel):
    preco_tonelada: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class ProjetoResumo(ORMModel):
    id: int
    nome: str
    tipo: TipoProjeto


class CreditoOut(ORMModel):
    id: int
    codigo_serial: str
    ano_referencia: int
    toneladas_co2: Decimal
    status: StatusCredito
    preco_tonelada: Decimal | None
    a_venda: bool
    hash_registro: str
    criado_em: datetime
    projeto: ProjetoResumo
    proprietario: UsuarioResumo


class ValidacaoEntrada(BaseModel):
    resultado: ResultadoValidacao
    parecer: str | None = Field(default=None, max_length=1000)


class ValidacaoOut(ORMModel):
    id: int
    credito_id: int
    resultado: ResultadoValidacao
    parecer: str | None
    hash_registro: str
    criado_em: datetime
    auditor: UsuarioResumo
