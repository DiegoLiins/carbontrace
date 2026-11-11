from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.base import ORMModel
from app.schemas.creditos import ProjetoResumo
from app.schemas.usuarios import UsuarioResumo


class CompraEntrada(BaseModel):
    credito_id: int = Field(gt=0)
    preco_tonelada: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class CreditoResumo(ORMModel):
    id: int
    codigo_serial: str
    projeto: ProjetoResumo


class TransacaoOut(ORMModel):
    id: int
    codigo: str
    credito: CreditoResumo
    vendedor: UsuarioResumo
    comprador: UsuarioResumo
    toneladas_co2: Decimal
    preco_tonelada: Decimal
    valor_total: Decimal
    hash_registro: str
    criado_em: datetime
