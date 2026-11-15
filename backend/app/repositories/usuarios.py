from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.erros import NaoEncontrado
from app.models import LogAuditoria, PerfilAcesso, Usuario


def buscar_por_id(db: Session, id_usuario: int) -> Usuario | None:
    return db.get(Usuario, id_usuario)


def buscar_por_email(db: Session, email: str) -> Usuario | None:
    return db.execute(select(Usuario).where(Usuario.email == email.lower())).unique().scalar_one_or_none()


def id_perfil(db: Session, nome: str) -> int:
    id_ = db.scalar(select(PerfilAcesso.id_perfil).where(PerfilAcesso.nome == nome))
    if id_ is None:
        raise NaoEncontrado(f"Perfil {nome} não cadastrado na tabela perfil")
    return id_


def ultimo_logout(db: Session, id_usuario: int) -> int | None:
    return db.scalar(select(func.max(LogAuditoria.id_log))
                     .where(LogAuditoria.id_usuario == id_usuario, LogAuditoria.acao == "LOGOUT"))
