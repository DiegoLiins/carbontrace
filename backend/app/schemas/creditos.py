from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.base import ORMModel, Preco, Quantidade
from app.schemas.organizacoes import EmpresaResumo
from app.schemas.projetos import ProjetoResumo


class CreditoOut(ORMModel):
    id_credito: int
    id_projeto: int
    id_monitoramento: int | None = None
    codigo_rastreabilidade: str
    quantidade_tco2e: Decimal
    origem_emissao: str
    data_emissao: date
    status: str
    projeto: ProjetoResumo


class CarteiraOut(ORMModel):
    id_carteira_credito: int
    id_empresa: int
    quantidade_disponivel: Decimal
    quantidade_bloqueada: Decimal
    atualizado_em: datetime | None = None
    credito: CreditoOut


class OfertaCriacao(BaseModel):
    id_credito: int
    quantidade: Quantidade
    preco_tco2e: Preco


class OfertaOut(ORMModel):
    id_oferta: int
    id_empresa: int
    empresa: EmpresaResumo
    credito: CreditoOut
    quantidade_ofertada: Decimal
    quantidade_restante: Decimal
    preco_tco2e: Decimal
    status: str
    criado_em: datetime
