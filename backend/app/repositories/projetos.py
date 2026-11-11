from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import Projeto


def obter_projeto(db: Session, projeto_id: int) -> Projeto:
    projeto = db.get(Projeto, projeto_id)
    if not projeto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Projeto não encontrado")
    return projeto
