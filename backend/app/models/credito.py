from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.comum import StatusCredito
from app.models.projeto import Projeto
from app.models.usuario import Usuario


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
