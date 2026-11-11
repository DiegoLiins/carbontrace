from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Credito


def obter_credito(db: Session, credito_id: int, bloquear: bool = False) -> Credito:
    consulta = select(Credito).where(Credito.id == credito_id)
    if bloquear:
        consulta = consulta.with_for_update()
    credito = db.execute(consulta).unique().scalar_one_or_none()
    if not credito:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Crédito não encontrado")
    return credito
