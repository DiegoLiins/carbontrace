from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.credito import Credito
from app.models.usuario import Usuario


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
