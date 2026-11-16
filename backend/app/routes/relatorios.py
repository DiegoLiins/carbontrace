import csv
import io
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.auth.deps import usuario_atual
from app.core.database import get_db
from app.core.erros import RegraViolada
from app.models import Usuario
from app.services import relatorios as svc

router = APIRouter(tags=["Relatórios e dashboard"])

CAMPOS_CSV = ["id_projeto", "nome", "tipo", "status", "empresa", "certificadora", "creditos", "gerado_tco2e",
              "validado_tco2e", "pendente_tco2e", "reprovado_tco2e", "cancelado_tco2e", "comercializado_tco2e",
              "valor_comercializado", "transacoes"]


def filtros(
    data_inicio: date | None = Query(default=None, description="Início do período (AAAA-MM-DD)"),
    data_fim: date | None = Query(default=None, description="Fim do período (AAAA-MM-DD)"),
    id_projeto: int | None = Query(default=None, ge=1),
    tipo: str | None = Query(default=None, max_length=50),
    status_projeto: Literal["EM_ANALISE", "AGUARDANDO_CERTIFICACAO", "APROVADO", "REJEITADO", "SUSPENSO"] | None = None,
    id_empresa: int | None = Query(default=None, ge=1),
    id_certificadora: int | None = Query(default=None, ge=1),
    origem: Literal["APROVACAO_PROJETO", "MONITORAMENTO"] | None = None,
    situacao: Literal["PENDENTE_VALIDACAO", "VALIDADO", "REPROVADO", "CANCELADO"] | None = None,
) -> svc.Filtros:
    if data_inicio and data_fim and data_fim < data_inicio:
        raise RegraViolada("O fim do período deve ser igual ou posterior ao início", "PERIODO_INVALIDO")
    return svc.Filtros(data_inicio, data_fim, id_projeto, tipo, status_projeto, id_empresa, id_certificadora, origem, situacao)


@router.get("/dashboard", summary="Indicadores do dashboard (créditos e tCO₂e separados)")
def dashboard(db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return svc.dashboard(db)


@router.get("/relatorios/ambiental", summary="Relatório ambiental com filtros: totais, por projeto, mês, tipo e medições")
def relatorio_ambiental(f: svc.Filtros = Depends(filtros), db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.relatorio(db, usuario, f)


@router.get("/relatorios/co2", summary="tCO₂e por projeto (mesmos filtros do relatório ambiental)")
def relatorio(f: svc.Filtros = Depends(filtros), db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.relatorio(db, usuario, f)["por_projeto"]


@router.get("/relatorios/co2.csv", summary="Relatório por projeto em CSV (mesmos filtros)")
def relatorio_csv(f: svc.Filtros = Depends(filtros), db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    saida = io.StringIO()
    escritor = csv.DictWriter(saida, fieldnames=CAMPOS_CSV, delimiter=";", extrasaction="ignore")
    escritor.writeheader()
    for linha in svc.relatorio(db, usuario, f)["por_projeto"]:
        # Evita injeção de fórmulas ao abrir o CSV em planilhas.
        escritor.writerow({k: ("'" + v if isinstance(v, str) and v[:1] in "=+-@" else v) for k, v in linha.items()})
    return StreamingResponse(iter([saida.getvalue()]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": "attachment; filename=relatorio_co2.csv"})
