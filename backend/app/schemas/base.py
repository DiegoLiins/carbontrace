
from pydantic import BaseModel, ConfigDict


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
