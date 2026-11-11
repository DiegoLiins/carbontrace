from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def agora_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


class Perfil(str, Enum):
    ADMIN = "ADMIN"
    VENDEDOR = "VENDEDOR"
    COMPRADOR = "COMPRADOR"
    AUDITOR = "AUDITOR"


class TipoProjeto(str, Enum):
    REFLORESTAMENTO = "REFLORESTAMENTO"
    ENERGIA_RENOVAVEL = "ENERGIA_RENOVAVEL"
    EFICIENCIA_ENERGETICA = "EFICIENCIA_ENERGETICA"
    CONSERVACAO_FLORESTAL = "CONSERVACAO_FLORESTAL"
    AGRICULTURA = "AGRICULTURA"
    RESIDUOS = "RESIDUOS"
    OUTRO = "OUTRO"


class StatusProjeto(str, Enum):
    ATIVO = "ATIVO"
    INATIVO = "INATIVO"


class StatusCredito(str, Enum):
    PENDENTE = "PENDENTE"
    VALIDADO = "VALIDADO"
    REJEITADO = "REJEITADO"
    VENDIDO = "VENDIDO"


class ResultadoValidacao(str, Enum):
    APROVADO = "APROVADO"
    REJEITADO = "REJEITADO"


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(160), unique=True)
    senha_hash: Mapped[str] = mapped_column(String(255))
    perfil: Mapped[str] = mapped_column(String(20))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Projeto(Base):
    __tablename__ = "projetos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(160))
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    tipo: Mapped[str] = mapped_column(String(40))
    localizacao: Mapped[str] = mapped_column(String(160))
    metodologia: Mapped[str | None] = mapped_column(String(120), nullable=True)
    area_hectares: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default=StatusProjeto.ATIVO.value)
    proprietario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    proprietario: Mapped[Usuario] = relationship(lazy="joined")


class Credito(Base):
    __tablename__ = "creditos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo_serial: Mapped[str] = mapped_column(String(64), unique=True)
    projeto_id: Mapped[int] = mapped_column(ForeignKey("projetos.id"))
    ano_referencia: Mapped[int] = mapped_column(Integer)
    toneladas_co2: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(String(20), default=StatusCredito.PENDENTE.value)
    proprietario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    preco_tonelada: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    a_venda: Mapped[bool] = mapped_column(Boolean, default=False)
    hash_registro: Mapped[str] = mapped_column(String(64))
    criado_em: Mapped[datetime] = mapped_column(DateTime)

    projeto: Mapped[Projeto] = relationship(lazy="joined")
    proprietario: Mapped[Usuario] = relationship(lazy="joined")


class Validacao(Base):
    __tablename__ = "validacoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    credito_id: Mapped[int] = mapped_column(ForeignKey("creditos.id"), unique=True)
    auditor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    resultado: Mapped[str] = mapped_column(String(20))
    parecer: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    hash_registro: Mapped[str] = mapped_column(String(64))
    criado_em: Mapped[datetime] = mapped_column(DateTime)

    auditor: Mapped[Usuario] = relationship(lazy="joined")


class Transacao(Base):
    __tablename__ = "transacoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(64), unique=True)
    credito_id: Mapped[int] = mapped_column(ForeignKey("creditos.id"), unique=True)
    vendedor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    comprador_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    toneladas_co2: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    preco_tonelada: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    valor_total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    hash_registro: Mapped[str] = mapped_column(String(64))
    criado_em: Mapped[datetime] = mapped_column(DateTime)

    credito: Mapped[Credito] = relationship(lazy="joined")
    vendedor: Mapped[Usuario] = relationship(foreign_keys=[vendedor_id], lazy="joined")
    comprador: Mapped[Usuario] = relationship(foreign_keys=[comprador_id], lazy="joined")


class RegistroHash(Base):
    __tablename__ = "registros_hash"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entidade: Mapped[str] = mapped_column(String(20))
    entidade_id: Mapped[int] = mapped_column(Integer)
    hash_registro: Mapped[str] = mapped_column(String(64))
    hash_anterior: Mapped[str] = mapped_column(String(64))
    hash_atual: Mapped[str] = mapped_column(String(64), unique=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime)


class AuditoriaHash(Base):
    __tablename__ = "auditorias_hash"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    executado_por: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    total_registros: Mapped[int] = mapped_column(Integer)
    registros_integros: Mapped[int] = mapped_column(Integer)
    divergencias: Mapped[int] = mapped_column(Integer)
    integro: Mapped[bool] = mapped_column(Boolean)
    detalhes: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora_utc)

    executor: Mapped[Usuario] = relationship(lazy="joined")
