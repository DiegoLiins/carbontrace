import re
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Quantidade = Annotated[Decimal, Field(gt=0, max_digits=15, decimal_places=4)]
Preco = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def validar_forca_senha(senha: str) -> str:
    if (
        len(senha) < 8
        or not any(c.isupper() for c in senha)
        or not any(c.islower() for c in senha)
        or not any(c.isdigit() for c in senha)
        or len(senha.encode("utf-8")) > 72
    ):
        raise ValueError(
            "A senha deve ter de 8 caracteres a 72 bytes, com letras maiúsculas, minúsculas e números"
        )
    return senha


def nao_nulo(v):
    if v is None:
        raise ValueError("Este campo não pode ser nulo")
    return v


def somente_digitos(tamanho: int, nome: str):
    def validar(v: str | None) -> str | None:
        if v is None:
            return v
        digitos = re.sub(r"\D", "", v)
        if len(digitos) != tamanho:
            raise ValueError(f"{nome} deve ter {tamanho} dígitos")
        return digitos

    return validar


def validar_link(v: str | None) -> str | None:
    if v is not None and not re.match(r"^https?://[^\s]+$", v):
        raise ValueError("Informe um link começando com http:// ou https://")
    return v
