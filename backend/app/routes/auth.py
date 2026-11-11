from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.auth.deps import usuario_atual
from app.core.database import get_db
from app.models import Usuario
from app.schemas import LoginEntrada, TokenOut, UsuarioOut, UsuarioRegistro
from app.services import autenticacao, usuarios
from app.services.autenticacao import limpar_tentativas

__all__ = ["router", "limpar_tentativas"]

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/registrar", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED, summary="Autocadastro (Vendedor ou Comprador)")
def registrar(dados: UsuarioRegistro, db: Session = Depends(get_db)):
    return usuarios.registrar(db, dados.nome, dados.email, dados.senha, dados.perfil)


@router.post("/login", response_model=TokenOut, summary="Login com limite de tentativas")
def login(dados: LoginEntrada, request: Request, db: Session = Depends(get_db)):
    token, usuario = autenticacao.autenticar(db, dados.email, dados.senha, request.client.host if request.client else "anon")
    return TokenOut(access_token=token, usuario=UsuarioOut.model_validate(usuario))


@router.get("/me", response_model=UsuarioOut, summary="Usuário autenticado")
def me(usuario: Usuario = Depends(usuario_atual)):
    return usuario
