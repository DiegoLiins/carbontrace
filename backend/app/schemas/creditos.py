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
    situacao: Literal["PENDENTE_VALIDACAO", "VALIDADO", "REPROVADO", "CANCELADO"] | None = None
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
    quantidade_em_pedidos: Decimal = Decimal("0")
    quantidade_livre: Decimal | None = None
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


class ResumoCreditoOut(ORMModel):
    id_credito: int
    situacao: str
    emitido: Decimal
    disponivel: Decimal
    bloqueado: Decimal
    anunciado: Decimal
    na_emissora: Decimal
    em_outras_empresas: Decimal
    empresas_com_saldo: int
    disponivel_para_venda: bool
    integro: bool


class MovimentacaoOut(ORMModel):
    tipo: str
    data_hora: datetime
    quantidade: Decimal | None = None
    status: str | None = None
    descricao: str | None = None
    empresa_origem: EmpresaResumo | None = None
    empresa_destino: EmpresaResumo | None = None
    usuario: UsuarioResumo | None = None
    id_transacao: int | None = None
    id_oferta: int | None = None
    preco_tco2e: Decimal | None = None
    hash: str | None = None
