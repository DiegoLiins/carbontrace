from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.auditoria import AuditoriaOut
from app.schemas.transacoes import TransacaoOut


class LinhaRelatorioProjeto(BaseModel):
    projeto_id: int
    projeto: str
    tipo: str
    creditos: int
    toneladas_validadas: Decimal
    toneladas_vendidas: Decimal


class LinhaRelatorioAno(BaseModel):
    ano: int
    toneladas_validadas: Decimal
    toneladas_vendidas: Decimal


class RelatorioCO2Out(BaseModel):
    total_toneladas_evitadas: Decimal
    total_toneladas_vendidas: Decimal
    total_creditos_validados: int
    por_projeto: list[LinhaRelatorioProjeto]
    por_ano: list[LinhaRelatorioAno]
    por_tipo: dict[str, Decimal]
    gerado_em: datetime


class DashboardOut(BaseModel):
    total_projetos: int
    projetos_ativos: int
    total_creditos: int
    creditos_por_status: dict[str, int]
    toneladas_validadas: Decimal
    toneladas_vendidas: Decimal
    toneladas_pendentes: Decimal
    volume_financeiro: Decimal
    total_transacoes: int
    usuarios_por_perfil: dict[str, int]
    transacoes_por_mes: list[dict]
    toneladas_por_tipo: list[dict]
    ultimas_transacoes: list[TransacaoOut]
    ultima_auditoria: AuditoriaOut | None
