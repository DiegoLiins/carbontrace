from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis
from app.core.database import get_db, verificar_conexao
from app.models import Perfil, Usuario
from app.services import saude as svc

router = APIRouter(tags=["Infra"])


@router.get("/health", include_in_schema=False)
@router.get("/api/health", summary="Saúde da API e conexão com o banco (público)")
def health():
    conectado, latencia = verificar_conexao()
    return {"status": "ok" if conectado else "degradado", "banco": "ok" if conectado else "indisponivel",
            "latencia_ms": latencia}


@router.get("/api/health/banco", summary="Diagnóstico da conexão: estrutura, triggers, privilégios e pool (Administrador)")
def health_banco(db: Session = Depends(get_db), _: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR))):
    return svc.diagnostico(db)
