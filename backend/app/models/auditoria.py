from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.comum import agora_utc
from app.models.usuario import Usuario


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
