from collections.abc import Callable

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.security import decodificar_token
from app.core.database import get_db
from app.core.erros import AcessoNegado, NaoAutenticado
from app.models import Perfil, Usuario
from app.repositories.usuarios import buscar_por_id

bearer = HTTPBearer(auto_error=False)


def usuario_atual(
    cred: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> Usuario:
    nao_autenticado = NaoAutenticado("Não autenticado")
    if cred is None or cred.scheme.lower() != "bearer":
        raise nao_autenticado
    try:
        payload = decodificar_token(cred.credentials)
        usuario_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise nao_autenticado
    usuario = buscar_por_id(db, usuario_id)
    if usuario is None or not usuario.ativo:
        raise nao_autenticado
    return usuario


def exigir_perfis(*perfis: Perfil) -> Callable[..., Usuario]:
    permitidos = {p.value for p in perfis}

    def verificador(usuario: Usuario = Depends(usuario_atual)) -> Usuario:
        if usuario.perfil not in permitidos:
            raise AcessoNegado("Acesso negado para este perfil")
        return usuario

    return verificador
