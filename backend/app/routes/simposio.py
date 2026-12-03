from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis
from app.core.database import get_db
from app.models import Perfil, Usuario
from app.services import simposio as svc

router = APIRouter(tags=["Simpósio"])


@router.get("/verificar/{hash_atual}", summary="Verificação pública de um registro do ledger (QR Code do certificado)")
def verificar(hash_atual: str = Path(pattern=r"^[0-9a-fA-F]{64}$"), db: Session = Depends(get_db)):
    return svc.verificar_publico(db, hash_atual)


@router.get("/painel/simposio", summary="Painel ao vivo: compras dos avaliadores e fila do Auditor")
def painel(db: Session = Depends(get_db), _: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR, Perfil.AUDITOR))):
    return svc.painel(db)
