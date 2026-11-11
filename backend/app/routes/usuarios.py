from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis
from app.core.database import get_db
from app.models import Perfil, Usuario
from app.schemas import UsuarioAtualizacao, UsuarioCriacaoAdmin, UsuarioOut
from app.services import usuarios

router = APIRouter(prefix="/usuarios", tags=["Usuários"])
somente_admin = exigir_perfis(Perfil.ADMIN)


@router.get("", response_model=list[UsuarioOut], summary="Listar usuários (Admin)")
def listar(perfil: Perfil | None = Query(default=None), db: Session = Depends(get_db), _: Usuario = Depends(somente_admin)):
    return usuarios.listar(db, perfil)


@router.post("", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED, summary="Criar usuário de qualquer perfil (Admin)")
def criar(dados: UsuarioCriacaoAdmin, db: Session = Depends(get_db), _: Usuario = Depends(somente_admin)):
    return usuarios.criar(db, dados.nome, dados.email, dados.senha, dados.perfil)


@router.patch("/{usuario_id}", response_model=UsuarioOut, summary="Alterar nome, perfil ou situação (Admin)")
def atualizar(usuario_id: int, dados: UsuarioAtualizacao, db: Session = Depends(get_db), admin: Usuario = Depends(somente_admin)):
    return usuarios.atualizar(db, usuario_id, admin, dados.nome, dados.perfil, dados.ativo)
