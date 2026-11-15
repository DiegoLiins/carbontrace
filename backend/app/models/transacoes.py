from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, CHAR, JSON, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.creditos import Credito, Oferta
from app.models.organizacoes import Empresa, Usuario


class Transacao(Base):
    __tablename__ = "transacao"

    id_transacao: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_empresa_origem: Mapped[int] = mapped_column(ForeignKey("empresa.id_empresa"))
    id_empresa_destino: Mapped[int] = mapped_column(ForeignKey("empresa.id_empresa"))
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"))
    id_oferta: Mapped[int | None] = mapped_column(ForeignKey("oferta.id_oferta"))
    tipo: Mapped[str] = mapped_column(String(15))
    status: Mapped[str] = mapped_column(String(10))
    data_transacao: Mapped[datetime] = mapped_column(DateTime)
    descricao: Mapped[str | None] = mapped_column(Text)

    empresa_origem: Mapped[Empresa] = relationship(foreign_keys=[id_empresa_origem], lazy="joined")
    empresa_destino: Mapped[Empresa] = relationship(foreign_keys=[id_empresa_destino], lazy="joined")
    solicitante: Mapped[Usuario] = relationship(lazy="joined")
    oferta: Mapped[Oferta | None] = relationship(lazy="joined")
    itens: Mapped[list["ItemTransacao"]] = relationship(lazy="selectin", order_by="ItemTransacao.id_credito")
    auditorias: Mapped[list["AuditoriaTransacao"]] = relationship(lazy="selectin", order_by="AuditoriaTransacao.id_auditoria")

    @property
    def quantidade_total(self) -> Decimal:
        return sum((i.quantidade for i in self.itens), Decimal("0"))

    @property
    def valor_total(self) -> Decimal | None:
        if self.tipo != "COMPRA_VENDA":
            return None
        return sum((i.quantidade * (i.preco_unitario or 0) for i in self.itens), Decimal("0")).quantize(Decimal("0.01"))


class ItemTransacao(Base):
    __tablename__ = "item_transacao"

    id_item_transacao: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_transacao: Mapped[int] = mapped_column(ForeignKey("transacao.id_transacao"))
    id_credito: Mapped[int] = mapped_column(ForeignKey("credito.id_credito"))
    quantidade: Mapped[Decimal] = mapped_column(Numeric(15, 4))
    preco_unitario: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))

    credito: Mapped[Credito] = relationship(lazy="joined")


class AuditoriaTransacao(Base):
    __tablename__ = "auditoria_transacao"

    id_auditoria: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_transacao: Mapped[int] = mapped_column(ForeignKey("transacao.id_transacao"))
    id_usuario: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"))
    resultado: Mapped[str] = mapped_column(String(10))
    parecer: Mapped[str | None] = mapped_column(Text)
    data_auditoria: Mapped[datetime] = mapped_column(DateTime)

    auditor: Mapped[Usuario] = relationship(lazy="joined")


class HistoricoLedger(Base):
    __tablename__ = "historico_ledger"

    id_historico: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    id_transacao: Mapped[int] = mapped_column(ForeignKey("transacao.id_transacao"))
    hash_anterior: Mapped[str | None] = mapped_column(CHAR(64))
    hash_atual: Mapped[str] = mapped_column(CHAR(64))
    dados_registro: Mapped[dict] = mapped_column(JSON)
    registrado_em: Mapped[datetime] = mapped_column(DateTime)


class LogAuditoria(Base):
    __tablename__ = "log_auditoria"

    id_log: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    id_usuario: Mapped[int | None] = mapped_column(ForeignKey("usuario.id_usuario"))
    acao: Mapped[str] = mapped_column(String(100))
    entidade: Mapped[str] = mapped_column(String(100))
    id_registro_afetado: Mapped[str | None] = mapped_column(String(100))
    detalhes: Mapped[dict | None] = mapped_column(JSON)
    data_hora: Mapped[datetime] = mapped_column(DateTime)
    endereco_ip: Mapped[str | None] = mapped_column(String(45))

    usuario: Mapped[Usuario | None] = relationship(lazy="joined")
