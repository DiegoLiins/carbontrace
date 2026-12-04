from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.auth.deps import ip_cliente, usuario_atual
from app.core.database import get_db
from app.config import get_settings
from app.models import Usuario
from app.schemas import AcessoAvaliadorEntrada, LoginEntrada, TokenOut, UsuarioOut, UsuarioRegistro
from app.services import autenticacao, avaliadores, usuarios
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


@router.get("/avaliador", summary="Informa se o acesso de avaliador está ativo")
def avaliador_ativo():
    return {"ativo": get_settings().login_avaliador, "dominio": get_settings().avaliador_dominio}


@router.post("/avaliador", response_model=TokenOut,
             summary="Acesso de avaliador: o primeiro acesso cria um Comprador na empresa compradora fictícia")
def entrar_avaliador(dados: AcessoAvaliadorEntrada, request: Request, db: Session = Depends(get_db)):
    token, usuario = avaliadores.entrar(db, dados.login, dados.senha, ip_cliente(request) or "anon")
    return TokenOut(access_token=token, usuario=UsuarioOut.model_validate(usuario))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT,
             summary="Encerrar a sessão (revoga os tokens emitidos até agora)")
def logout(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    autenticacao.encerrar_sessoes(db, usuario, ip_cliente(request))


@router.get("/me", response_model=UsuarioOut, summary="Usuário autenticado")
def me(usuario: Usuario = Depends(usuario_atual)):
    return usuario
