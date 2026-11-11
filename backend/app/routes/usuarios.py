from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import exigir_perfis
from app.core.security import hash_senha
from app.models import Perfil, Usuario
from app.schemas import UsuarioAtualizacao, UsuarioCriacaoAdmin, UsuarioOut

router = APIRouter(prefix="/usuarios", tags=["Usuários"])
somente_admin = exigir_perfis(Perfil.ADMIN)


@router.get("", response_model=list[UsuarioOut])
def listar(perfil: Perfil | None = Query(default=None), db: Session = Depends(get_db), _: Usuario = Depends(somente_admin)):
    consulta = select(Usuario).order_by(Usuario.id)
    if perfil:
        consulta = consulta.where(Usuario.perfil == perfil.value)
    return db.execute(consulta).scalars().all()


@router.post("", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED)
def criar(dados: UsuarioCriacaoAdmin, db: Session = Depends(get_db), _: Usuario = Depends(somente_admin)):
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


@router.patch("/{usuario_id}", response_model=UsuarioOut)
def atualizar(
    usuario_id: int,
    dados: UsuarioAtualizacao,
    db: Session = Depends(get_db),
    admin: Usuario = Depends(somente_admin),
):
    usuario = db.get(Usuario, usuario_id)
    if not usuario:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")
    if usuario.id == admin.id and (dados.ativo is False or (dados.perfil and dados.perfil != Perfil.ADMIN)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Não é possível rebaixar ou desativar a si mesmo")
    if dados.nome is not None:
        usuario.nome = dados.nome.strip()
    if dados.perfil is not None:
        usuario.perfil = dados.perfil.value
    if dados.ativo is not None:
        usuario.ativo = dados.ativo
    db.commit()
    db.refresh(usuario)
    return usuario
