from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models import (
    Perfil,
)
from app.schemas.base import ORMModel, nao_nulo, validar_forca_senha


class UsuarioBase(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _email_tamanho(cls, v: str) -> str:
        if len(v) > 160:
            raise ValueError("O e-mail deve ter no máximo 160 caracteres")
        return v




class UsuarioRegistro(UsuarioBase):
    senha: str = Field(min_length=8, max_length=72)
    perfil: Perfil = Perfil.COMPRADOR

    _senha = field_validator("senha")(validar_forca_senha)


class UsuarioCriacaoAdmin(UsuarioRegistro):
    pass


class UsuarioAtualizacao(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    perfil: Perfil | None = None
    ativo: bool | None = None

    _sem_nulos = field_validator("nome", "perfil", "ativo")(nao_nulo)


class UsuarioOut(ORMModel):
    id: int
    nome: str
    email: str
    perfil: Perfil
    ativo: bool
    criado_em: datetime | None = None


class UsuarioResumo(ORMModel):
    id: int
    nome: str
    perfil: Perfil


class LoginEntrada(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=1, max_length=72)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioOut
