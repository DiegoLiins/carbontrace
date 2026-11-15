import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.auth.deps import usuario_atual
from app.core.database import get_db
from app.models import Usuario
from app.services import relatorios as svc

router = APIRouter(tags=["Relatórios e dashboard"])


@router.get("/dashboard", summary="Indicadores do dashboard (créditos e tCO₂e separados)")
def dashboard(db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return svc.dashboard(db)


@router.get("/relatorios/co2", summary="tCO₂e emitidas e comercializadas por projeto")
def relatorio(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.relatorio_co2(db, usuario)


@router.get("/relatorios/co2.csv", summary="Relatório de CO₂ em CSV")
def relatorio_csv(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    saida = io.StringIO()
    linhas = svc.relatorio_co2(db, usuario)
    campos = ["id_projeto", "nome", "tipo", "status", "id_empresa", "creditos", "emitido_tco2e", "comercializado_tco2e"]
    escritor = csv.DictWriter(saida, fieldnames=campos, delimiter=";")
    escritor.writeheader()
    for linha in linhas:
        # Evita injeção de fórmulas ao abrir o CSV em planilhas.
        escritor.writerow({k: ("'" + v if isinstance(v, str) and v[:1] in "=+-@" else v) for k, v in linha.items()})
    return StreamingResponse(iter([saida.getvalue()]), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": "attachment; filename=relatorio_co2.csv"})
