from sqlalchemy.orm import Session

from app.core.erros import NaoEncontrado
from app.models import Projeto


def obter_projeto(db: Session, projeto_id: int) -> Projeto:
    projeto = db.get(Projeto, projeto_id)
    if not projeto:
        raise NaoEncontrado("Projeto não encontrado")
    return projeto
