from typing import TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.erros import NaoEncontrado

M = TypeVar("M")


def obter(db: Session, modelo: type[M], id_: int, mensagem: str, bloquear: bool = False) -> M:
    """Busca pela chave primária; com `bloquear`, usa SELECT … FOR UPDATE."""
    chave = modelo.__mapper__.primary_key[0]
    consulta = select(modelo).where(chave == id_)
    if bloquear:
        # Leitura com bloqueio vê o último commit; populate_existing evita reaproveitar o objeto antigo da sessão.
        consulta = consulta.with_for_update(of=modelo).execution_options(populate_existing=True)
    registro = db.execute(consulta).unique().scalar_one_or_none()
    if registro is None:
        raise NaoEncontrado(mensagem)
    return registro
