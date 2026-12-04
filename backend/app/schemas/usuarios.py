from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models import Perfil
from app.schemas.base import ORMModel, nao_nulo, somente_digitos, validar_forca_senha
from app.schemas.organizacoes import CertificadoraResumo, EmpresaCriacao, EmpresaResumo


class UsuarioBase(BaseModel):
    nome: str = Field(min_length=2, max_length=150)
    cpf: str
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)

    _cpf = field_validator("cpf")(somente_digitos(11, "O CPF"))
    _senha = field_validator("senha")(validar_forca_senha)

    @field_validator("email")
    @classmethod
    def _email_tamanho(cls, v: str) -> str:
        if len(v) > 150:
            raise ValueError("O e-mail deve ter no máximo 150 caracteres")
        return v


class UsuarioRegistro(UsuarioBase):
    """Autocadastro: Vendedor ou Comprador, criando a empresa (status PENDENTE)."""

    perfil: Perfil = Perfil.COMPRADOR
    empresa: EmpresaCriacao


class UsuarioCriacaoAdmin(UsuarioBase):
    perfil: Perfil
    id_empresa: int | None = None
    id_certificadora: int | None = None


class UsuarioAtualizacao(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=150)
    perfil: Perfil | None = None
    ativo: bool | None = None
    id_empresa: int | None = None
    id_certificadora: int | None = None

    _sem_nulos = field_validator("nome", "perfil", "ativo")(nao_nulo)


class UsuarioResumo(ORMModel):
    id_usuario: int
    nome: str
    perfil: Perfil


class UsuarioOut(UsuarioResumo):
    cpf: str
    email: str
    ativo: bool
    criado_em: datetime | None = None
    id_empresa: int | None = None
    id_certificadora: int | None = None
    empresa: EmpresaResumo | None = None
    certificadora: CertificadoraResumo | None = None


class LoginEntrada(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=1, max_length=72)


class AcessoAvaliadorEntrada(BaseModel):
    login: str = Field(min_length=3, max_length=60, description="nome.sobrenome; o domínio dos avaliadores é acrescentado")
    senha: str = Field(min_length=4, max_length=72)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioOut
