from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis
from app.core.database import get_db
from app.models import Perfil, Usuario
from app.schemas import UsuarioAtualizacao, UsuarioCriacaoAdmin, UsuarioOut
from app.services import usuarios

router = APIRouter(prefix="/usuarios", tags=["Usuários"])
somente_admin = exigir_perfis(Perfil.ADMINISTRADOR)


@router.get("", response_model=list[UsuarioOut], summary="Listar usuários (Administrador)")
def listar(perfil: Perfil | None = Query(default=None), db: Session = Depends(get_db), _: Usuario = Depends(somente_admin)):
    return usuarios.listar(db, perfil)


@router.post("", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED, summary="Criar usuário (Administrador)")
def criar(dados: UsuarioCriacaoAdmin, db: Session = Depends(get_db), admin: Usuario = Depends(somente_admin)):
    return usuarios.criar(db, dados, admin)


@router.patch("/{id_usuario}", response_model=UsuarioOut, summary="Alterar nome, perfil, vínculo ou situação (Administrador)")
def atualizar(id_usuario: int, dados: UsuarioAtualizacao, db: Session = Depends(get_db), admin: Usuario = Depends(somente_admin)):
    return usuarios.atualizar(db, id_usuario, admin, dados.model_dump(exclude_unset=True))
