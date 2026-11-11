from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Usuario


def buscar_por_id(db: Session, usuario_id: int) -> Usuario | None:
    return db.get(Usuario, usuario_id)


def buscar_por_email(db: Session, email: str) -> Usuario | None:
    return db.execute(select(Usuario).where(Usuario.email == email.lower())).scalar_one_or_none()
