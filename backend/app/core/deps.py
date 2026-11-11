from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decodificar_token
from app.models import Perfil, Usuario
from app.repositories.usuarios import buscar_por_id

bearer = HTTPBearer(auto_error=False)


def usuario_atual(
    cred: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> Usuario:
    nao_autenticado = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não autenticado",
        headers={"WWW-Authenticate": "Bearer"},
    )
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
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acesso negado para este perfil")
        return usuario

    return verificador
