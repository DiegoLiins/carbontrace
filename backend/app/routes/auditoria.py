from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis, ip_cliente, usuario_atual
from app.core.database import get_db
from app.models import HistoricoLedger, LogAuditoria, Perfil, Usuario
from app.schemas import LedgerOut, LogOut, PaginaOut, VerificacaoOut, VerificacaoTransacaoOut
from app.services import ledger
from app.services import transacoes as svc_transacoes

router = APIRouter(tags=["Auditoria e integridade"])
auditores = exigir_perfis(Perfil.ADMINISTRADOR, Perfil.AUDITOR)


@router.get("/ledger", response_model=PaginaOut[LedgerOut], summary="Histórico do ledger (cadeia de HASH)")
def listar_ledger(pagina: int = Query(default=1, ge=1), tamanho: int = Query(default=20, ge=1, le=100),
                  db: Session = Depends(get_db), _: Usuario = Depends(auditores)):
    total = db.scalar(select(func.count()).select_from(HistoricoLedger))
    itens = db.execute(select(HistoricoLedger).order_by(HistoricoLedger.id_historico.desc())
                       .offset((pagina - 1) * tamanho).limit(tamanho)).scalars().all()
    return {"itens": itens, "total": total, "pagina": pagina, "tamanho": tamanho}


@router.post("/ledger/verificar", response_model=VerificacaoOut, summary="Verificar a cadeia inteira (RF07)")
def verificar(request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(auditores)):
    return ledger.verificar_cadeia(db, usuario, ip_cliente(request))


@router.get("/ledger/transacoes/{id_transacao}", response_model=VerificacaoTransacaoOut, summary="Verificar o HASH de uma transação")
def verificar_transacao(id_transacao: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    svc_transacoes.garantir_acesso(svc_transacoes.obter_transacao(db, id_transacao), usuario)
    return ledger.verificar_transacao(db, id_transacao)


@router.get("/logs", response_model=PaginaOut[LogOut], summary="Log de auditoria do sistema")
def listar_logs(pagina: int = Query(default=1, ge=1), tamanho: int = Query(default=50, ge=1, le=200),
                acao: str | None = Query(default=None, max_length=50),
                db: Session = Depends(get_db), _: Usuario = Depends(auditores)):
    filtro = select(LogAuditoria)
    if acao:
        filtro = filtro.where(LogAuditoria.acao == acao)
    total = db.scalar(select(func.count()).select_from(filtro.subquery()))
    itens = db.execute(filtro.order_by(LogAuditoria.id_log.desc()).offset((pagina - 1) * tamanho).limit(tamanho)).scalars().all()
    return {"itens": itens, "total": total, "pagina": pagina, "tamanho": tamanho}
