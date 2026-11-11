from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import exigir_perfis, usuario_atual
from app.models import Perfil, Projeto, StatusProjeto, TipoProjeto, Usuario
from app.schemas import ProjetoAtualizacao, ProjetoCriacao, ProjetoOut

router = APIRouter(prefix="/projetos", tags=["Projetos"])


def obter_projeto(db: Session, projeto_id: int) -> Projeto:
    projeto = db.get(Projeto, projeto_id)
    if not projeto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Projeto não encontrado")
    return projeto


def garantir_dono_ou_admin(projeto: Projeto, usuario: Usuario) -> None:
    if usuario.perfil != Perfil.ADMIN.value and projeto.proprietario_id != usuario.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Apenas o proprietário pode alterar o projeto")


@router.get("", response_model=list[ProjetoOut])
def listar(
    meus: bool = False,
    tipo: TipoProjeto | None = None,
    status_projeto: StatusProjeto | None = Query(default=None, alias="status"),
    busca: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    consulta = select(Projeto).order_by(Projeto.id.desc())
    if meus:
        consulta = consulta.where(Projeto.proprietario_id == usuario.id)
    if tipo:
        consulta = consulta.where(Projeto.tipo == tipo.value)
    if status_projeto:
        consulta = consulta.where(Projeto.status == status_projeto.value)
    if busca:
        consulta = consulta.where(Projeto.nome.ilike(f"%{busca}%"))
    return db.execute(consulta).scalars().all()


@router.get("/{projeto_id}", response_model=ProjetoOut)
def detalhar(projeto_id: int, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return obter_projeto(db, projeto_id)


@router.post("", response_model=ProjetoOut, status_code=status.HTTP_201_CREATED)
def criar(
    dados: ProjetoCriacao,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(exigir_perfis(Perfil.VENDEDOR, Perfil.ADMIN)),
):
    projeto = Projeto(
        **dados.model_dump(exclude={"tipo"}),
        tipo=dados.tipo.value,
        status=StatusProjeto.ATIVO.value,
        proprietario_id=usuario.id,
    )
    db.add(projeto)
    db.commit()
    db.refresh(projeto)
    return projeto


@router.patch("/{projeto_id}", response_model=ProjetoOut)
def atualizar(
    projeto_id: int,
    dados: ProjetoAtualizacao,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(exigir_perfis(Perfil.VENDEDOR, Perfil.ADMIN)),
):
    projeto = obter_projeto(db, projeto_id)
    garantir_dono_ou_admin(projeto, usuario)
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        setattr(projeto, campo, valor.value if hasattr(valor, "value") else valor)
    db.commit()
    db.refresh(projeto)
    return projeto


@router.delete("/{projeto_id}", status_code=status.HTTP_204_NO_CONTENT)
def inativar(
    projeto_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(exigir_perfis(Perfil.VENDEDOR, Perfil.ADMIN)),
):
    """Projetos não são excluídos fisicamente (preservam o histórico de créditos); são inativados."""
    projeto = obter_projeto(db, projeto_id)
    garantir_dono_ou_admin(projeto, usuario)
    projeto.status = StatusProjeto.INATIVO.value
    db.commit()
