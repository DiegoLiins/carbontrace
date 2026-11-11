import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import criar_token, hash_senha, verificar_senha
from app.deps import usuario_atual
from app.models import Perfil, Usuario
from app.schemas import LoginEntrada, TokenOut, UsuarioOut, UsuarioRegistro

router = APIRouter(prefix="/auth", tags=["Autenticação"])

PERFIS_AUTOCADASTRO = {Perfil.VENDEDOR, Perfil.COMPRADOR}
_tentativas: dict[str, deque] = defaultdict(deque)
# Hash fixo para equalizar o tempo de resposta quando o e-mail não existe.
_HASH_FICTICIO = hash_senha("senha-ficticia-para-tempo-constante")


def _checar_limite(chave: str) -> None:
    s = get_settings()
    agora = time.monotonic()
    fila = _tentativas[chave]
    while fila and agora - fila[0] > s.login_janela_segundos:
        fila.popleft()
    if len(fila) >= s.login_max_tentativas:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitas tentativas de login. Tente novamente mais tarde.",
        )


def limpar_tentativas() -> None:
    _tentativas.clear()


@router.post("/registrar", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
def registrar(dados: UsuarioRegistro, db: Session = Depends(get_db)):
    if dados.perfil not in PERFIS_AUTOCADASTRO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Autocadastro permitido apenas para Vendedor ou Comprador",
        )
    usuario = Usuario(
        nome=dados.nome.strip(),
        email=dados.email.lower(),
        senha_hash=hash_senha(dados.senha),
        perfil=dados.perfil.value,
        ativo=True,
    )
    db.add(usuario)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="E-mail já cadastrado")
    db.refresh(usuario)
    return usuario


@router.post("/login", response_model=TokenOut)
def login(dados: LoginEntrada, request: Request, db: Session = Depends(get_db)):
    chave = f"{request.client.host if request.client else 'anon'}:{dados.email.lower()}"
    _checar_limite(chave)
    # A tentativa é contada antes da verificação para que requisições concorrentes não excedam o limite.
    instante = time.monotonic()
    _tentativas[chave].append(instante)
    try:
        usuario = db.execute(select(Usuario).where(Usuario.email == dados.email.lower())).scalar_one_or_none()
    except Exception:
        # Falha de infraestrutura (ex.: banco indisponível) não conta como tentativa de credencial.
        if instante in _tentativas[chave]:
            _tentativas[chave].remove(instante)
        raise
    senha_ok = verificar_senha(dados.senha, usuario.senha_hash if usuario else _HASH_FICTICIO)
    if not usuario or not senha_ok or not usuario.ativo:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="E-mail ou senha inválidos")
    _tentativas.pop(chave, None)
    return TokenOut(access_token=criar_token(usuario.id, usuario.perfil), usuario=UsuarioOut.model_validate(usuario))


@router.get("/me", response_model=UsuarioOut)
def me(usuario: Usuario = Depends(usuario_atual)):
    return usuario
