from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models import StatusProjeto, TipoRegistroEmissao
from app.schemas.base import ORMModel, Quantidade, nao_nulo, validar_link
from app.schemas.organizacoes import CertificadoraResumo, EmpresaResumo, MetodologiaOut
from app.schemas.usuarios import UsuarioResumo


class _ProjetoCampos(BaseModel):
    descricao: str | None = Field(default=None, max_length=5000)
    tipo: str | None = Field(default=None, max_length=50)
    localizacao: str | None = Field(default=None, max_length=255)
    area_hectares: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    data_inicio: date | None = None
    data_termino_prevista: date | None = None
    id_certificadora: int | None = None
    metodologias: list[int] | None = Field(default=None, max_length=20)

    @model_validator(mode="after")
    def _datas(self):
        if self.data_inicio and self.data_termino_prevista and self.data_termino_prevista < self.data_inicio:
            raise ValueError("A data de término prevista deve ser posterior ao início")
        return self


class ProjetoCriacao(_ProjetoCampos):
    nome: str = Field(min_length=3, max_length=150)


class ProjetoAtualizacao(_ProjetoCampos):
    nome: str | None = Field(default=None, min_length=3, max_length=150)
    data_termino_real: date | None = None
    id_usuario_responsavel: int | None = None

    _sem_nulos = field_validator("nome", "id_usuario_responsavel")(nao_nulo)


class ProjetoResumo(ORMModel):
    id_projeto: int
    nome: str
    tipo: str | None = None
    status: str
    id_empresa: int
    empresa: EmpresaResumo
    localizacao: str | None = None
    certificadora: CertificadoraResumo | None = None


class ProjetoOut(ProjetoResumo):
    descricao: str | None = None
    localizacao: str | None = None
    area_hectares: Decimal | None = None
    data_inicio: date | None = None
    data_termino_prevista: date | None = None
    data_termino_real: date | None = None
    criado_em: datetime | None = None
    id_certificadora: int | None = None
    certificadora: CertificadoraResumo | None = None
    responsavel: UsuarioResumo
    metodologias: list[MetodologiaOut] = Field(default_factory=list, validation_alias="lista_metodologias")


class DecisaoProjeto(BaseModel):
    aprovado: bool
    parecer: str | None = Field(default=None, max_length=2000)
    quantidade_creditos: Quantidade | None = None


class SituacaoProjeto(BaseModel):
    status: StatusProjeto


class MonitoramentoCriacao(BaseModel):
    periodo_inicio: date
    periodo_fim: date
    descricao: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def _periodo(self):
        if self.periodo_fim < self.periodo_inicio:
            raise ValueError("O fim do período deve ser igual ou posterior ao início")
        return self


class RegistroEmissaoCriacao(BaseModel):
    tipo: TipoRegistroEmissao
    quantidade_tco2e: Quantidade
    data_registro: date
    descricao: str | None = Field(default=None, max_length=2000)


class RegistroEmissaoOut(ORMModel):
    id_registro: int
    tipo: str
    quantidade_tco2e: Decimal
    data_registro: date
    descricao: str | None = None


class MonitoramentoOut(ORMModel):
    id_monitoramento: int
    id_projeto: int
    periodo_inicio: date
    periodo_fim: date
    descricao: str | None = None
    status: str
    detalhamento_status: str | None = None
    registrado_em: datetime | None = None
    registros: list[RegistroEmissaoOut] = []
    saldo_liquido_tco2e: Decimal


class DecisaoMonitoramento(BaseModel):
    aprovado: bool
    detalhamento: str | None = Field(default=None, max_length=2000)


class EvidenciaCriacao(BaseModel):
    titulo: str = Field(min_length=3, max_length=150)
    descricao: str | None = Field(default=None, max_length=2000)
    tipo: str = Field(min_length=2, max_length=50)
    caminho_arquivo: str = Field(max_length=500)
    id_monitoramento: int | None = None

    _link = field_validator("caminho_arquivo")(validar_link)


class EvidenciaOut(ORMModel):
    id_evidencia: int
    id_projeto: int
    id_monitoramento: int | None = None
    titulo: str
    descricao: str | None = None
    tipo: str
    caminho_arquivo: str
    data_envio: datetime


class EventoProjetoOut(ORMModel):
    id_log: int
    acao: str
    entidade: str
    id_registro_afetado: str | None = None
    detalhes: dict | list | None = None
    data_hora: datetime
    usuario: UsuarioResumo | None = None
