from datetime import datetime

from sqlalchemy import Boolean, CHAR, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class PerfilAcesso(Base):
    __tablename__ = "perfil"

    id_perfil: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(50))
    descricao: Mapped[str | None] = mapped_column(String(255))


class Empresa(Base):
    __tablename__ = "empresa"

    id_empresa: Mapped[int] = mapped_column(Integer, primary_key=True)
    razao_social: Mapped[str] = mapped_column(String(150))
    nome_fantasia: Mapped[str | None] = mapped_column(String(150))
    cnpj: Mapped[str] = mapped_column(CHAR(14))
    email: Mapped[str | None] = mapped_column(String(150))
    data_cadastro: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(20))


class Certificadora(Base):
    __tablename__ = "certificadora"

    id_certificadora: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(150))
    cnpj: Mapped[str] = mapped_column(CHAR(14))
    licenca: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(150))
    site: Mapped[str | None] = mapped_column(String(255))
    pais: Mapped[str] = mapped_column(String(60))
    data_cadastro: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(10))


class Usuario(Base):
    __tablename__ = "usuario"

    id_usuario: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_perfil: Mapped[int] = mapped_column(ForeignKey("perfil.id_perfil"))
    id_empresa: Mapped[int | None] = mapped_column(ForeignKey("empresa.id_empresa"))
    id_certificadora: Mapped[int | None] = mapped_column(ForeignKey("certificadora.id_certificadora"))
    nome: Mapped[str] = mapped_column(String(150))
    cpf: Mapped[str] = mapped_column(CHAR(11))
    email: Mapped[str] = mapped_column(String(150))
    senha_hash: Mapped[str] = mapped_column(String(255))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime | None] = mapped_column(DateTime)

    perfil_acesso: Mapped[PerfilAcesso] = relationship(lazy="joined")
    empresa: Mapped[Empresa | None] = relationship(lazy="joined")
    certificadora: Mapped[Certificadora | None] = relationship(lazy="joined")

    @property
    def perfil(self) -> str:
        return self.perfil_acesso.nome


class Endereco(Base):
    __tablename__ = "endereco"

    id_endereco: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_empresa: Mapped[int | None] = mapped_column(ForeignKey("empresa.id_empresa"))
    id_usuario: Mapped[int | None] = mapped_column(ForeignKey("usuario.id_usuario"))
    id_certificadora: Mapped[int | None] = mapped_column(ForeignKey("certificadora.id_certificadora"))
    cep: Mapped[str] = mapped_column(CHAR(8))
    logradouro: Mapped[str] = mapped_column(String(150))
    numero: Mapped[str] = mapped_column(String(20))
    complemento: Mapped[str | None] = mapped_column(String(100))
    bairro: Mapped[str] = mapped_column(String(100))
    cidade: Mapped[str] = mapped_column(String(100))
    estado: Mapped[str] = mapped_column(CHAR(2))
    pais: Mapped[str] = mapped_column(String(60))
    tipo: Mapped[str] = mapped_column(String(30))


class Telefone(Base):
    __tablename__ = "telefone"

    id_telefone: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_empresa: Mapped[int | None] = mapped_column(ForeignKey("empresa.id_empresa"))
    id_usuario: Mapped[int | None] = mapped_column(ForeignKey("usuario.id_usuario"))
    id_certificadora: Mapped[int | None] = mapped_column(ForeignKey("certificadora.id_certificadora"))
    numero: Mapped[str] = mapped_column(String(20))
    tipo: Mapped[str] = mapped_column(String(10))
    principal: Mapped[bool] = mapped_column(Boolean, default=False)
