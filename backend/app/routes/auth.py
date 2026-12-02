from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.auth.deps import ip_cliente, usuario_atual
from app.core.database import get_db
from app.config import get_settings
from app.models import Usuario
from app.schemas import AcessoVisitanteEntrada, LoginEntrada, TokenOut, UsuarioOut, UsuarioRegistro
from app.services import autenticacao, usuarios, visitantes
from app.services.autenticacao import limpar_tentativas

__all__ = ["router", "limpar_tentativas"]

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/registrar", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED,
             summary="Autocadastro de Vendedor ou Comprador com a empresa (status PENDENTE)")
def registrar(dados: UsuarioRegistro, request: Request, db: Session = Depends(get_db)):
    return usuarios.registrar(db, dados, ip_cliente(request))


@router.post("/login", response_model=TokenOut, summary="Login com limite de tentativas")
def login(dados: LoginEntrada, request: Request, db: Session = Depends(get_db)):
    token, usuario = autenticacao.autenticar(db, dados.email, dados.senha, ip_cliente(request) or "anon")
    return TokenOut(access_token=token, usuario=UsuarioOut.model_validate(usuario))


@router.get("/visitante", summary="Informa se o acesso de visitante (sem senha) está ativo")
def visitante_ativo():
    return {"ativo": get_settings().login_visitante}


@router.post("/visitante", response_model=TokenOut,
             summary="Entrar como visitante: cria uma conta própria do perfil escolhido, sem senha")
def entrar_visitante(dados: AcessoVisitanteEntrada, request: Request, db: Session = Depends(get_db)):
    token, usuario = visitantes.entrar(db, dados.perfil, ip_cliente(request) or "anon")
    return TokenOut(access_token=token, usuario=UsuarioOut.model_validate(usuario))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT,
             summary="Encerrar a sessão (revoga os tokens emitidos até agora)")
def logout(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    autenticacao.encerrar_sessoes(db, usuario, ip_cliente(request))


@router.get("/me", response_model=UsuarioOut, summary="Usuário autenticado")
def me(usuario: Usuario = Depends(usuario_atual)):
    return usuario
