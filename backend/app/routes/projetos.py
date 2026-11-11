from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis, usuario_atual
from app.core.database import get_db
from app.models import Perfil, StatusProjeto, TipoProjeto, Usuario
from app.repositories.projetos import obter_projeto
from app.schemas import ProjetoAtualizacao, ProjetoCriacao, ProjetoOut
from app.services import projetos

router = APIRouter(prefix="/projetos", tags=["Projetos"])
vendedor_ou_admin = exigir_perfis(Perfil.VENDEDOR, Perfil.ADMIN)


@router.get("", response_model=list[ProjetoOut], summary="Listar projetos")
def listar(
    meus: bool = False,
    tipo: TipoProjeto | None = None,
    status_projeto: StatusProjeto | None = Query(default=None, alias="status"),
    busca: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    return projetos.listar(db, usuario, meus, tipo, status_projeto, busca)


@router.get("/{projeto_id}", response_model=ProjetoOut, summary="Detalhar projeto")
def detalhar(projeto_id: int, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return obter_projeto(db, projeto_id)


@router.post("", response_model=ProjetoOut, status_code=status.HTTP_201_CREATED, summary="Cadastrar projeto")
def criar(dados: ProjetoCriacao, db: Session = Depends(get_db), usuario: Usuario = Depends(vendedor_ou_admin)):
    return projetos.criar(db, dados.model_dump(exclude={"tipo"}), dados.tipo, usuario)


@router.patch("/{projeto_id}", response_model=ProjetoOut, summary="Atualizar projeto (dono ou Admin)")
def atualizar(projeto_id: int, dados: ProjetoAtualizacao, db: Session = Depends(get_db), usuario: Usuario = Depends(vendedor_ou_admin)):
    return projetos.atualizar(db, projeto_id, dados.model_dump(exclude_unset=True), usuario)


@router.delete("/{projeto_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Inativar projeto (dono ou Admin)")
def inativar(projeto_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(vendedor_ou_admin)):
    projetos.inativar(db, projeto_id, usuario)
