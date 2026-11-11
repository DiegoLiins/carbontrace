from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis, usuario_atual
from app.core.database import get_db
from app.models import Perfil, Usuario
from app.schemas import CompraEntrada, TransacaoOut
from app.services import transacoes

router = APIRouter(prefix="/transacoes", tags=["Transações"])


@router.post("", response_model=TransacaoOut, status_code=status.HTTP_201_CREATED, summary="Comprar crédito ofertado (Comprador)")
def comprar(dados: CompraEntrada, db: Session = Depends(get_db), comprador: Usuario = Depends(exigir_perfis(Perfil.COMPRADOR))):
    return transacoes.comprar(db, dados.credito_id, dados.preco_tonelada, comprador)


@router.get("", response_model=list[TransacaoOut], summary="Listar transações (escopo por perfil)")
def listar(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return transacoes.listar(db, usuario)


@router.get("/{transacao_id}", response_model=TransacaoOut, summary="Detalhar transação")
def detalhar(transacao_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return transacoes.detalhar(db, transacao_id, usuario)
