from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models import ResultadoAuditoria
from app.schemas.base import ORMModel, Preco, Quantidade
from app.schemas.organizacoes import EmpresaResumo
from app.schemas.projetos import ProjetoResumo
from app.schemas.usuarios import UsuarioResumo


class CompraEntrada(BaseModel):
    id_oferta: int
    quantidade: Quantidade
    preco_esperado: Preco


class TransferenciaEntrada(BaseModel):
    id_credito: int
    id_empresa_destino: int
    quantidade: Quantidade
    descricao: str | None = Field(default=None, max_length=2000)


class AuditoriaEntrada(BaseModel):
    resultado: ResultadoAuditoria
    parecer: str = Field(min_length=3, max_length=2000)


class CreditoResumo(ORMModel):
    id_credito: int
    codigo_rastreabilidade: str
    id_projeto: int
    projeto: ProjetoResumo


class ItemTransacaoOut(ORMModel):
    id_credito: int
    quantidade: Decimal
    preco_unitario: Decimal | None = None
    credito: CreditoResumo


class AuditoriaTransacaoOut(ORMModel):
    id_auditoria: int
    resultado: str
    parecer: str | None = None
    data_auditoria: datetime
    auditor: UsuarioResumo


class TransacaoOut(ORMModel):
    id_transacao: int
    tipo: str
    status: str
    data_transacao: datetime
    descricao: str | None = None
    id_oferta: int | None = None
    empresa_origem: EmpresaResumo
    empresa_destino: EmpresaResumo
    solicitante: UsuarioResumo
    itens: list[ItemTransacaoOut]
    auditorias: list[AuditoriaTransacaoOut]
    quantidade_total: Decimal
    valor_total: Decimal | None = None
