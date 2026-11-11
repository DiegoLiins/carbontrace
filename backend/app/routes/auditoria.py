from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis, usuario_atual
from app.core.database import get_db
from app.core.hashing import HASH_GENESIS
from app.models import AuditoriaHash, Perfil, RegistroHash, Usuario
from app.schemas import AuditoriaOut, VerificacaoRegistroOut
from app.services.ledger import executar_auditoria, verificar_elo

router = APIRouter(prefix="/auditoria", tags=["Auditoria de HASH"])
auditor_ou_admin = exigir_perfis(Perfil.AUDITOR, Perfil.ADMIN)


@router.post("/hash", response_model=AuditoriaOut, status_code=status.HTTP_201_CREATED)
def auditar(db: Session = Depends(get_db), usuario: Usuario = Depends(auditor_ou_admin)):
    """RF07 — Recalcula todos os HASHES e verifica o encadeamento da cadeia de registros."""
    return executar_auditoria(db, usuario)


@router.get("/hash", response_model=list[AuditoriaOut])
def historico(
    limite: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
    _: Usuario = Depends(auditor_ou_admin),
):
    return db.execute(select(AuditoriaHash).order_by(AuditoriaHash.id.desc()).limit(limite)).unique().scalars().all()


@router.get("/hash/{auditoria_id}", response_model=AuditoriaOut)
def detalhar(auditoria_id: int, db: Session = Depends(get_db), _: Usuario = Depends(auditor_ou_admin)):
    auditoria = db.get(AuditoriaHash, auditoria_id)
    if not auditoria:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Auditoria não encontrada")
    return auditoria


@router.get("/cadeia")
def cadeia(
    limite: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
    _: Usuario = Depends(auditor_ou_admin),
):
    elos = db.execute(select(RegistroHash).order_by(RegistroHash.id.desc()).limit(limite)).scalars().all()
    return [
        {
            "id": e.id,
            "entidade": e.entidade,
            "entidade_id": e.entidade_id,
            "hash_registro": e.hash_registro,
            "hash_anterior": e.hash_anterior,
            "hash_atual": e.hash_atual,
            "criado_em": e.criado_em,
        }
        for e in elos
    ]


@router.get("/verificar/{entidade}/{entidade_id}", response_model=VerificacaoRegistroOut)
def verificar(
    entidade: Literal["CREDITO", "VALIDACAO", "TRANSACAO"],
    entidade_id: int,
    db: Session = Depends(get_db),
    _: Usuario = Depends(usuario_atual),
):
    """Verifica a integridade de um único registro (transparência para qualquer usuário autenticado)."""
    elo = db.execute(
        select(RegistroHash).where(RegistroHash.entidade == entidade, RegistroHash.entidade_id == entidade_id)
    ).scalar_one_or_none()
    if not elo:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Registro não encontrado na cadeia de HASH")
    anterior = db.execute(
        select(RegistroHash).where(RegistroHash.id < elo.id).order_by(RegistroHash.id.desc()).limit(1)
    ).scalar_one_or_none()
    motivos, recalculado = verificar_elo(db, elo, anterior.hash_atual if anterior else HASH_GENESIS)
    encadeamento_ok = not any("encadeamento" in m for m in motivos)
    return VerificacaoRegistroOut(
        entidade=entidade,
        entidade_id=entidade_id,
        hash_armazenado=elo.hash_registro,
        hash_recalculado=recalculado,
        encadeamento_ok=encadeamento_ok,
        integro=not motivos,
    )
