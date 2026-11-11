from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.erros import AcessoNegado
from app.models import Perfil, Projeto, StatusProjeto, TipoProjeto, Usuario
from app.repositories.projetos import obter_projeto


def garantir_dono_ou_admin(projeto: Projeto, usuario: Usuario) -> None:
    if usuario.perfil != Perfil.ADMIN.value and projeto.proprietario_id != usuario.id:
        raise AcessoNegado("Apenas o proprietário pode alterar o projeto")


def listar(db: Session, usuario: Usuario, meus: bool, tipo: TipoProjeto | None, status_projeto: StatusProjeto | None, busca: str | None) -> list[Projeto]:
    consulta = select(Projeto).order_by(Projeto.id.desc())
    if meus:
        consulta = consulta.where(Projeto.proprietario_id == usuario.id)
    if tipo:
        consulta = consulta.where(Projeto.tipo == tipo.value)
    if status_projeto:
        consulta = consulta.where(Projeto.status == status_projeto.value)
    if busca:
        consulta = consulta.where(Projeto.nome.ilike(f"%{busca}%"))
    return list(db.execute(consulta).scalars().all())


def criar(db: Session, dados: dict, tipo: TipoProjeto, usuario: Usuario) -> Projeto:
    """RF02 — Cadastra projeto ativo, de propriedade do usuário."""
    projeto = Projeto(**dados, tipo=tipo.value, status=StatusProjeto.ATIVO.value, proprietario_id=usuario.id)
    db.add(projeto)
    db.commit()
    db.refresh(projeto)
    return projeto


def atualizar(db: Session, projeto_id: int, alteracoes: dict, usuario: Usuario) -> Projeto:
    projeto = obter_projeto(db, projeto_id)
    garantir_dono_ou_admin(projeto, usuario)
    for campo, valor in alteracoes.items():
        setattr(projeto, campo, valor.value if hasattr(valor, "value") else valor)
    db.commit()
    db.refresh(projeto)
    return projeto


def inativar(db: Session, projeto_id: int, usuario: Usuario) -> None:
    """Projetos não são excluídos fisicamente (preservam o histórico de créditos); são inativados."""
    projeto = obter_projeto(db, projeto_id)
    garantir_dono_ou_admin(projeto, usuario)
    projeto.status = StatusProjeto.INATIVO.value
    db.commit()
