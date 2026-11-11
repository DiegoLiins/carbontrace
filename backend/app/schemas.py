from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import Perfil, ResultadoValidacao, StatusCredito, StatusProjeto, TipoProjeto


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def _validar_forca_senha(senha: str) -> str:
    if (
        len(senha) < 8
        or not any(c.isupper() for c in senha)
        or not any(c.islower() for c in senha)
        or not any(c.isdigit() for c in senha)
        or len(senha.encode("utf-8")) > 72
    ):
        raise ValueError(
            "A senha deve ter de 8 caracteres a 72 bytes, com letras maiúsculas, minúsculas e números"
        )
    return senha


# ---------- Usuários / Auth ----------
class UsuarioBase(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _email_tamanho(cls, v: str) -> str:
        if len(v) > 160:
            raise ValueError("O e-mail deve ter no máximo 160 caracteres")
        return v


def _nao_nulo(v):
    if v is None:
        raise ValueError("Este campo não pode ser nulo")
    return v


class UsuarioRegistro(UsuarioBase):
    senha: str = Field(min_length=8, max_length=72)
    perfil: Perfil = Perfil.COMPRADOR

    _senha = field_validator("senha")(_validar_forca_senha)


class UsuarioCriacaoAdmin(UsuarioRegistro):
    pass


class UsuarioAtualizacao(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    perfil: Perfil | None = None
    ativo: bool | None = None

    _sem_nulos = field_validator("nome", "perfil", "ativo")(_nao_nulo)


class UsuarioOut(ORMModel):
    id: int
    nome: str
    email: str
    perfil: Perfil
    ativo: bool
    criado_em: datetime | None = None


class UsuarioResumo(ORMModel):
    id: int
    nome: str
    perfil: Perfil


class LoginEntrada(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=1, max_length=72)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioOut


# ---------- Projetos ----------
class ProjetoBase(BaseModel):
    nome: str = Field(min_length=3, max_length=160)
    descricao: str | None = Field(default=None, max_length=5000)
    tipo: TipoProjeto
    localizacao: str = Field(min_length=2, max_length=160)
    metodologia: str | None = Field(default=None, max_length=120)
    area_hectares: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class ProjetoCriacao(ProjetoBase):
    pass


class ProjetoAtualizacao(BaseModel):
    nome: str | None = Field(default=None, min_length=3, max_length=160)
    descricao: str | None = Field(default=None, max_length=5000)
    tipo: TipoProjeto | None = None
    localizacao: str | None = Field(default=None, min_length=2, max_length=160)
    metodologia: str | None = Field(default=None, max_length=120)
    area_hectares: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    status: StatusProjeto | None = None

    _sem_nulos = field_validator("nome", "tipo", "localizacao", "status")(_nao_nulo)


class ProjetoOut(ORMModel):
    id: int
    nome: str
    descricao: str | None
    tipo: TipoProjeto
    localizacao: str
    metodologia: str | None
    area_hectares: Decimal | None
    status: StatusProjeto
    proprietario: UsuarioResumo
    criado_em: datetime | None = None
    atualizado_em: datetime | None = None


# ---------- Créditos ----------
class CreditoGeracao(BaseModel):
    projeto_id: int = Field(gt=0)
    ano_referencia: int = Field(ge=2000, le=2100)
    toneladas_co2: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class CreditoOferta(BaseModel):
    preco_tonelada: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class ProjetoResumo(ORMModel):
    id: int
    nome: str
    tipo: TipoProjeto


class CreditoOut(ORMModel):
    id: int
    codigo_serial: str
    ano_referencia: int
    toneladas_co2: Decimal
    status: StatusCredito
    preco_tonelada: Decimal | None
    a_venda: bool
    hash_registro: str
    criado_em: datetime
    projeto: ProjetoResumo
    proprietario: UsuarioResumo


class ValidacaoEntrada(BaseModel):
    resultado: ResultadoValidacao
    parecer: str | None = Field(default=None, max_length=1000)


class ValidacaoOut(ORMModel):
    id: int
    credito_id: int
    resultado: ResultadoValidacao
    parecer: str | None
    hash_registro: str
    criado_em: datetime
    auditor: UsuarioResumo


# ---------- Transações ----------
class CompraEntrada(BaseModel):
    credito_id: int = Field(gt=0)
    preco_tonelada: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class CreditoResumo(ORMModel):
    id: int
    codigo_serial: str
    projeto: ProjetoResumo


class TransacaoOut(ORMModel):
    id: int
    codigo: str
    credito: CreditoResumo
    vendedor: UsuarioResumo
    comprador: UsuarioResumo
    toneladas_co2: Decimal
    preco_tonelada: Decimal
    valor_total: Decimal
    hash_registro: str
    criado_em: datetime


# ---------- Auditoria ----------
class Divergencia(BaseModel):
    registro_id: int
    entidade: str
    entidade_id: int
    motivo: str


class AuditoriaOut(ORMModel):
    id: int
    total_registros: int
    registros_integros: int
    divergencias: int
    integro: bool
    detalhes: list[Divergencia] | None = None
    criado_em: datetime
    executor: UsuarioResumo


class VerificacaoRegistroOut(BaseModel):
    entidade: str
    entidade_id: int
    hash_armazenado: str
    hash_recalculado: str
    encadeamento_ok: bool
    integro: bool


class PaginaOut(BaseModel):
    total: int
    itens: list


# ---------- Relatórios / Dashboard ----------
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
