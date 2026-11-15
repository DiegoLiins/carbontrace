from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, ForeignKeyConstraint, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.organizacoes import Certificadora, Empresa, Usuario


class Metodologia(Base):
    __tablename__ = "metodologia"

    id_metodologia: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(150))
    versao: Mapped[str] = mapped_column(String(30))
    descricao: Mapped[str | None] = mapped_column(Text)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)


class ProjetoMetodologia(Base):
    __tablename__ = "projeto_metodologia"

    id_projeto: Mapped[int] = mapped_column(ForeignKey("projeto.id_projeto"), primary_key=True)
    id_metodologia: Mapped[int] = mapped_column(ForeignKey("metodologia.id_metodologia"), primary_key=True)
    data_associacao: Mapped[date] = mapped_column(Date)

    metodologia: Mapped[Metodologia] = relationship(lazy="joined")


class Projeto(Base):
    __tablename__ = "projeto"

    id_projeto: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_empresa: Mapped[int] = mapped_column(ForeignKey("empresa.id_empresa"))
    id_certificadora: Mapped[int | None] = mapped_column(ForeignKey("certificadora.id_certificadora"))
    id_usuario_responsavel: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"))
    nome: Mapped[str] = mapped_column(String(150))
    descricao: Mapped[str | None] = mapped_column(Text)
    tipo: Mapped[str | None] = mapped_column(String(50))
    localizacao: Mapped[str | None] = mapped_column(String(255))
    area_hectares: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    data_inicio: Mapped[date | None] = mapped_column(Date)
    data_termino_prevista: Mapped[date | None] = mapped_column(Date)
    data_termino_real: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30))
    criado_em: Mapped[datetime | None] = mapped_column(DateTime)

    empresa: Mapped[Empresa] = relationship(lazy="joined")
    certificadora: Mapped[Certificadora | None] = relationship(lazy="joined")
    responsavel: Mapped[Usuario] = relationship(lazy="joined")
    metodologias: Mapped[list[ProjetoMetodologia]] = relationship(lazy="selectin", order_by=ProjetoMetodologia.id_metodologia)

    @property
    def lista_metodologias(self) -> list[Metodologia]:
        return [pm.metodologia for pm in self.metodologias]


class Monitoramento(Base):
    __tablename__ = "monitoramento"

    id_monitoramento: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_projeto: Mapped[int] = mapped_column(ForeignKey("projeto.id_projeto"))
    periodo_inicio: Mapped[date] = mapped_column(Date)
    periodo_fim: Mapped[date] = mapped_column(Date)
    descricao: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20))
    detalhamento_status: Mapped[str | None] = mapped_column(Text)
    registrado_em: Mapped[datetime | None] = mapped_column(DateTime)

    registros: Mapped[list["RegistroEmissao"]] = relationship(lazy="selectin", order_by="RegistroEmissao.id_registro")

    @property
    def saldo_liquido_tco2e(self) -> Decimal:
        """Reduções + remoções − emissões registradas no período (base da emissão de créditos)."""
        return sum(
            (-r.quantidade_tco2e if r.tipo == "EMISSAO" else r.quantidade_tco2e for r in self.registros),
            Decimal("0"),
        )


class RegistroEmissao(Base):
    __tablename__ = "registro_emissao"

    id_registro: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_monitoramento: Mapped[int] = mapped_column(ForeignKey("monitoramento.id_monitoramento"))
    tipo: Mapped[str] = mapped_column(String(10))
    quantidade_tco2e: Mapped[Decimal] = mapped_column(Numeric(15, 4))
    data_registro: Mapped[date] = mapped_column(Date)
    descricao: Mapped[str | None] = mapped_column(Text)


class Evidencia(Base):
    __tablename__ = "evidencia"
    __table_args__ = (
        ForeignKeyConstraint(["id_monitoramento", "id_projeto"], ["monitoramento.id_monitoramento", "monitoramento.id_projeto"]),
    )

    id_evidencia: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_projeto: Mapped[int] = mapped_column(ForeignKey("projeto.id_projeto"))
    id_monitoramento: Mapped[int | None] = mapped_column(Integer)
    titulo: Mapped[str] = mapped_column(String(150))
    descricao: Mapped[str | None] = mapped_column(Text)
    tipo: Mapped[str] = mapped_column(String(50))
    caminho_arquivo: Mapped[str] = mapped_column(String(500))
    data_envio: Mapped[datetime] = mapped_column(DateTime)
