from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis
from app.core.database import estado_pool, get_db, verificar_conexao
from app.core.monitoramento import monitor
from app.models import Perfil, Usuario
from app.services import saude as svc

router = APIRouter(tags=["Infra"])


def _checar() -> tuple[bool, float | None]:
    conectado, latencia = verificar_conexao()
    if conectado:
        monitor.banco_ok()
    else:
        monitor.falha_banco("health check: SELECT 1 falhou")
    return conectado, latencia


@router.get("/health", include_in_schema=False)
@router.get("/api/health", summary="API viva e estado da conexão com o banco (público; sempre 200)")
def health():
    conectado, latencia = _checar()
    return {"status": "ok" if conectado else "degradado", "banco": "ok" if conectado else "indisponivel",
            "latencia_ms": latencia}


@router.get("/api/health/pronto", summary="Pronta para atender: 200 com banco ok, 503 sem banco (público)")
def pronto():
    conectado, latencia = _checar()
    return JSONResponse(status_code=200 if conectado else 503,
                        content={"pronto": conectado, "banco": "ok" if conectado else "indisponivel", "latencia_ms": latencia})


@router.get("/api/health/banco", summary="Diagnóstico da conexão: estrutura, triggers, privilégios e pool (Administrador)")
def health_banco(db: Session = Depends(get_db), _: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR))):
    return svc.diagnostico(db)


@router.get("/api/monitoramento", summary="Métricas em memória: rotas, tempos de resposta, erros e banco (Administrador)")
def monitoramento(_: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR))):
    conectado, latencia = _checar()
    dados = monitor.resumo()
    dados["banco"].update(latencia_ms=latencia, conectado=conectado, pool=estado_pool())
    return dados
