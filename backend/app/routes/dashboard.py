from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import usuario_atual
from app.models import (
    AuditoriaHash,
    Credito,
    Perfil,
    Projeto,
    StatusCredito,
    StatusProjeto,
    Transacao,
    Usuario,
)
from app.schemas import AuditoriaOut, DashboardOut, TransacaoOut

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _soma(db: Session, *condicoes) -> Decimal:
    return Decimal(db.scalar(select(func.coalesce(func.sum(Credito.toneladas_co2), 0)).where(*condicoes)))


@router.get("", response_model=DashboardOut)
def dashboard(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    """RF09 — Indicadores consolidados da plataforma."""
    creditos_por_status = {s.value: 0 for s in StatusCredito}
    for st, qtd in db.execute(select(Credito.status, func.count()).group_by(Credito.status)):
        creditos_por_status[st] = qtd

    usuarios_por_perfil = dict(db.execute(select(Usuario.perfil, func.count()).group_by(Usuario.perfil)).all())

    mes = func.date_format(Transacao.criado_em, "%Y-%m")
    transacoes_por_mes = [
        {"mes": m, "quantidade": int(q), "toneladas": float(t), "valor": float(v)}
        for m, q, t, v in db.execute(
            select(mes, func.count(), func.sum(Transacao.toneladas_co2), func.sum(Transacao.valor_total))
            .group_by(mes)
            .order_by(mes)
        )
    ]
    toneladas_por_tipo = [
        {"tipo": tipo, "toneladas": float(t)}
        for tipo, t in db.execute(
            select(Projeto.tipo, func.sum(Credito.toneladas_co2))
            .join(Projeto, Projeto.id == Credito.projeto_id)
            .where(Credito.status.in_((StatusCredito.VALIDADO.value, StatusCredito.VENDIDO.value)))
            .group_by(Projeto.tipo)
        )
    ]
    consulta_ultimas = select(Transacao).order_by(Transacao.id.desc()).limit(5)
    if usuario.perfil not in (Perfil.ADMIN.value, Perfil.AUDITOR.value):
        consulta_ultimas = consulta_ultimas.where(
            or_(Transacao.vendedor_id == usuario.id, Transacao.comprador_id == usuario.id)
        )
    ultimas = db.execute(consulta_ultimas).unique().scalars().all()
    ultima_auditoria = db.execute(select(AuditoriaHash).order_by(AuditoriaHash.id.desc()).limit(1)).unique().scalar_one_or_none()

    return DashboardOut(
        total_projetos=db.scalar(select(func.count(Projeto.id))) or 0,
        projetos_ativos=db.scalar(select(func.count(Projeto.id)).where(Projeto.status == StatusProjeto.ATIVO.value)) or 0,
        total_creditos=sum(creditos_por_status.values()),
        creditos_por_status=creditos_por_status,
        toneladas_validadas=_soma(db, Credito.status.in_((StatusCredito.VALIDADO.value, StatusCredito.VENDIDO.value))),
        toneladas_vendidas=_soma(db, Credito.status == StatusCredito.VENDIDO.value),
        toneladas_pendentes=_soma(db, Credito.status == StatusCredito.PENDENTE.value),
        volume_financeiro=Decimal(db.scalar(select(func.coalesce(func.sum(Transacao.valor_total), 0)))),
        total_transacoes=db.scalar(select(func.count(Transacao.id))) or 0,
        usuarios_por_perfil=usuarios_por_perfil,
        transacoes_por_mes=transacoes_por_mes,
        toneladas_por_tipo=toneladas_por_tipo,
        ultimas_transacoes=[TransacaoOut.model_validate(t) for t in ultimas],
        ultima_auditoria=AuditoriaOut.model_validate(ultima_auditoria) if ultima_auditoria else None,
    )
