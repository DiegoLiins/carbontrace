from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models import StatusCertificadora, StatusEmpresa
from app.schemas.base import ORMModel, nao_nulo, somente_digitos, validar_link


class EmpresaCriacao(BaseModel):
    razao_social: str = Field(min_length=2, max_length=150)
    nome_fantasia: str | None = Field(default=None, max_length=150)
    cnpj: str
    email: EmailStr | None = None

    _cnpj = field_validator("cnpj")(somente_digitos(14, "O CNPJ"))


class EmpresaAtualizacao(BaseModel):
    razao_social: str | None = Field(default=None, min_length=2, max_length=150)
    nome_fantasia: str | None = Field(default=None, max_length=150)
    email: EmailStr | None = None
    status: StatusEmpresa | None = None

    _sem_nulos = field_validator("razao_social", "status")(nao_nulo)


class EmpresaResumo(ORMModel):
    id_empresa: int
    razao_social: str
    nome_fantasia: str | None = None
    status: str


class EmpresaOut(EmpresaResumo):
    cnpj: str
    email: str | None = None
    data_cadastro: datetime | None = None


class CertificadoraCriacao(BaseModel):
    nome: str = Field(min_length=2, max_length=150)
    cnpj: str
    licenca: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = None
    site: str | None = Field(default=None, max_length=255)
    pais: str = Field(default="Brasil", min_length=2, max_length=60)

    _cnpj = field_validator("cnpj")(somente_digitos(14, "O CNPJ"))
    _site = field_validator("site")(validar_link)


class CertificadoraAtualizacao(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=150)
    licenca: str | None = Field(default=None, max_length=100)
    email: EmailStr | None = None
    site: str | None = Field(default=None, max_length=255)
    pais: str | None = Field(default=None, min_length=2, max_length=60)
    status: StatusCertificadora | None = None

    _sem_nulos = field_validator("nome", "pais", "status")(nao_nulo)
    _site = field_validator("site")(validar_link)


class CertificadoraResumo(ORMModel):
    id_certificadora: int
    nome: str
    status: str


class CertificadoraOut(CertificadoraResumo):
    cnpj: str
    licenca: str | None = None
    email: str | None = None
    site: str | None = None
    pais: str
    data_cadastro: datetime | None = None


class EnderecoEntrada(BaseModel):
    cep: str
    logradouro: str = Field(min_length=2, max_length=150)
    numero: str = Field(min_length=1, max_length=20)
    complemento: str | None = Field(default=None, max_length=100)
    bairro: str = Field(min_length=2, max_length=100)
    cidade: str = Field(min_length=2, max_length=100)
    estado: str = Field(pattern=r"^[A-Z]{2}$")
    pais: str = Field(default="Brasil", max_length=60)
    tipo: str = Field(default="COMERCIAL", max_length=30)

    _cep = field_validator("cep")(somente_digitos(8, "O CEP"))


class EnderecoOut(ORMModel):
    id_endereco: int
    cep: str
    logradouro: str
    numero: str
    complemento: str | None = None
    bairro: str
    cidade: str
    estado: str
    pais: str
    tipo: str


class TelefoneEntrada(BaseModel):
    numero: str = Field(pattern=r"^[0-9()+\- ]{8,20}$")
    tipo: str = Field(pattern=r"^(CELULAR|FIXO)$")
    principal: bool = False


class TelefoneOut(ORMModel):
    id_telefone: int
    numero: str
    tipo: str
    principal: bool


class MetodologiaCriacao(BaseModel):
    nome: str = Field(min_length=2, max_length=150)
    versao: str = Field(min_length=1, max_length=30)
    descricao: str | None = Field(default=None, max_length=5000)


class MetodologiaAtualizacao(BaseModel):
    descricao: str | None = Field(default=None, max_length=5000)
    ativo: bool | None = None


class MetodologiaOut(ORMModel):
    id_metodologia: int
    nome: str
    versao: str
    descricao: str | None = None
    ativo: bool
