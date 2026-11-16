from datetime import date, datetime
from decimal import Decimal

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.base import ORMModel, Preco, Quantidade
from app.schemas.organizacoes import EmpresaResumo
from app.schemas.projetos import ProjetoResumo
from app.schemas.usuarios import UsuarioResumo


class CreditoOut(ORMModel):
    id_credito: int
    id_projeto: int
    id_monitoramento: int | None = None
    codigo_rastreabilidade: str
    quantidade_tco2e: Decimal
    origem_emissao: str
    data_emissao: date
    status: str
    validacao: Literal["PENDENTE", "APROVADO", "REPROVADO"] | None = None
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


class ValidacaoEntrada(BaseModel):
    aprovado: bool
    justificativa: str = Field(min_length=10, max_length=2000)

    @field_validator("justificativa")
    @classmethod
    def _sem_espacos(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 10:
            raise ValueError("A justificativa deve ter pelo menos 10 caracteres")
        return v


class ValidacaoOut(ORMModel):
    id_log: int
    acao: str
    id_registro_afetado: str | None = None
    detalhes: dict | None = None
    data_hora: datetime
    usuario: UsuarioResumo | None = None
