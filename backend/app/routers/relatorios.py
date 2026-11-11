import csv
import io
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.deps import usuario_atual
from app.models import Credito, Projeto, StatusCredito, TipoProjeto, Usuario, agora_utc
from app.schemas import LinhaRelatorioAno, LinhaRelatorioProjeto, RelatorioCO2Out

router = APIRouter(prefix="/relatorios", tags=["Relatórios"])

VALIDOS = (StatusCredito.VALIDADO.value, StatusCredito.VENDIDO.value)
ZERO = Decimal("0.00")


def _filtros(ano_inicio, ano_fim, projeto_id, tipo, meus, usuario):
    condicoes = []
    if ano_inicio:
        condicoes.append(Credito.ano_referencia >= ano_inicio)
    if ano_fim:
        condicoes.append(Credito.ano_referencia <= ano_fim)
    if projeto_id:
        condicoes.append(Credito.projeto_id == projeto_id)
    if tipo:
        condicoes.append(Projeto.tipo == tipo.value)
    if meus:
        condicoes.append(Projeto.proprietario_id == usuario.id)
    return condicoes


def gerar_relatorio(db: Session, condicoes: list) -> RelatorioCO2Out:
    validadas = func.coalesce(func.sum(case((Credito.status.in_(VALIDOS), Credito.toneladas_co2), else_=0)), 0)
    vendidas = func.coalesce(
        func.sum(case((Credito.status == StatusCredito.VENDIDO.value, Credito.toneladas_co2), else_=0)), 0
    )
    qtd_validos = func.coalesce(func.sum(case((Credito.status.in_(VALIDOS), 1), else_=0)), 0)

    base = select().select_from(Credito).join(Projeto, Projeto.id == Credito.projeto_id).where(*condicoes)

    por_projeto = [
        LinhaRelatorioProjeto(
            projeto_id=r.id, projeto=r.nome, tipo=r.tipo, creditos=int(r.qtd),
            toneladas_validadas=Decimal(r.validadas), toneladas_vendidas=Decimal(r.vendidas),
        )
        for r in db.execute(
            base.add_columns(Projeto.id, Projeto.nome, Projeto.tipo, func.count(Credito.id).label("qtd"),
                             validadas.label("validadas"), vendidas.label("vendidas"))
            .group_by(Projeto.id, Projeto.nome, Projeto.tipo)
            .order_by(validadas.desc())
        )
    ]
    por_ano = [
        LinhaRelatorioAno(ano=r.ano, toneladas_validadas=Decimal(r.validadas), toneladas_vendidas=Decimal(r.vendidas))
        for r in db.execute(
            base.add_columns(Credito.ano_referencia.label("ano"), validadas.label("validadas"), vendidas.label("vendidas"))
            .group_by(Credito.ano_referencia)
            .order_by(Credito.ano_referencia)
        )
    ]
    por_tipo = {t.value: ZERO for t in TipoProjeto}
    for r in db.execute(base.add_columns(Projeto.tipo, validadas.label("validadas")).group_by(Projeto.tipo)):
        por_tipo[r.tipo] = Decimal(r.validadas)

    totais = db.execute(base.add_columns(validadas, vendidas, qtd_validos)).one()
    return RelatorioCO2Out(
        total_toneladas_evitadas=Decimal(totais[0]),
        total_toneladas_vendidas=Decimal(totais[1]),
        total_creditos_validados=int(totais[2]),
        por_projeto=por_projeto,
        por_ano=por_ano,
        por_tipo=por_tipo,
        gerado_em=agora_utc(),
    )


@router.get("/co2", response_model=RelatorioCO2Out)
def relatorio_co2(
    ano_inicio: int | None = Query(default=None, ge=2000, le=2100),
    ano_fim: int | None = Query(default=None, ge=2000, le=2100),
    projeto_id: int | None = None,
    tipo: TipoProjeto | None = None,
    meus: bool = False,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    """RF08 — Toneladas de CO₂ evitadas (créditos validados ou vendidos)."""
    return gerar_relatorio(db, _filtros(ano_inicio, ano_fim, projeto_id, tipo, meus, usuario))


@router.get("/co2.csv")
def relatorio_co2_csv(
    ano_inicio: int | None = Query(default=None, ge=2000, le=2100),
    ano_fim: int | None = Query(default=None, ge=2000, le=2100),
    projeto_id: int | None = None,
    tipo: TipoProjeto | None = None,
    meus: bool = False,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    rel = gerar_relatorio(db, _filtros(ano_inicio, ano_fim, projeto_id, tipo, meus, usuario))
    buffer = io.StringIO()
    escritor = csv.writer(buffer, delimiter=";")
    escritor.writerow(["projeto_id", "projeto", "tipo", "creditos", "toneladas_validadas", "toneladas_vendidas"])
    for linha in rel.por_projeto:
        escritor.writerow([
            linha.projeto_id, _csv_seguro(linha.projeto), linha.tipo, linha.creditos,
            linha.toneladas_validadas, linha.toneladas_vendidas,
        ])
    escritor.writerow([])
    escritor.writerow(["TOTAL", "", "", rel.total_creditos_validados, rel.total_toneladas_evitadas, rel.total_toneladas_vendidas])
    return StreamingResponse(
        iter(["\ufeff" + buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="relatorio-co2.csv"'},
    )


def _csv_seguro(valor: str) -> str:
    """Evita injeção de fórmulas ao abrir o CSV em planilhas."""
    return "'" + valor if valor and valor[0] in "=+-@\t\r" else valor
