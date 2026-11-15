from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, ForeignKeyConstraint, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.comum import agora_utc
from app.models.organizacoes import Empresa
from app.models.projetos import Projeto


class Credito(Base):
    __tablename__ = "credito"
    __table_args__ = (
        ForeignKeyConstraint(["id_monitoramento", "id_projeto"], ["monitoramento.id_monitoramento", "monitoramento.id_projeto"]),
    )

    id_credito: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_projeto: Mapped[int] = mapped_column(ForeignKey("projeto.id_projeto"))
    id_monitoramento: Mapped[int | None] = mapped_column(Integer)
    codigo_rastreabilidade: Mapped[str] = mapped_column(String(100))
    quantidade_tco2e: Mapped[Decimal] = mapped_column(Numeric(15, 4))
    origem_emissao: Mapped[str] = mapped_column(String(20))
    data_emissao: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(12))

    projeto: Mapped[Projeto] = relationship(lazy="joined")


class CarteiraCredito(Base):
    __tablename__ = "carteira_credito"

    id_carteira_credito: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_empresa: Mapped[int] = mapped_column(ForeignKey("empresa.id_empresa"))
    id_credito: Mapped[int] = mapped_column(ForeignKey("credito.id_credito"))
    quantidade_disponivel: Mapped[Decimal] = mapped_column(Numeric(15, 4), default=Decimal("0"))
    quantidade_bloqueada: Mapped[Decimal] = mapped_column(Numeric(15, 4), default=Decimal("0"))
    atualizado_em: Mapped[datetime | None] = mapped_column(DateTime, default=agora_utc, onupdate=agora_utc)

    empresa: Mapped[Empresa] = relationship(lazy="joined")
    credito: Mapped[Credito] = relationship(lazy="joined")


class Oferta(Base):
    __tablename__ = "oferta"
    __table_args__ = (
        ForeignKeyConstraint(["id_empresa", "id_credito"], ["carteira_credito.id_empresa", "carteira_credito.id_credito"]),
    )

    id_oferta: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_empresa: Mapped[int] = mapped_column(ForeignKey("empresa.id_empresa"))
    id_credito: Mapped[int] = mapped_column(ForeignKey("credito.id_credito"))
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"))
    quantidade_ofertada: Mapped[Decimal] = mapped_column(Numeric(15, 4))
    quantidade_restante: Mapped[Decimal] = mapped_column(Numeric(15, 4))
    preco_tco2e: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(String(10))
    criado_em: Mapped[datetime] = mapped_column(DateTime)
    atualizado_em: Mapped[datetime | None] = mapped_column(DateTime, default=agora_utc, onupdate=agora_utc)

    empresa: Mapped[Empresa] = relationship(lazy="joined")
    credito: Mapped[Credito] = relationship(lazy="joined")
