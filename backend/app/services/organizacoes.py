"""Empresas, certificadoras, metodologias e contatos (endereço/telefone)."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.erros import AcessoNegado, Conflito
from app.models import Certificadora, Empresa, Endereco, Metodologia, Perfil, StatusEmpresa, Telefone, Usuario, agora_utc
from app.repositories.comum import obter
from app.services.logs import registrar_log
from app.services.visitantes import empresa_de_visitante, eh_visitante, exigir_conta_de_visitante


def _salvar(db: Session, registro, mensagem_duplicado: str):
    db.add(registro)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflito(mensagem_duplicado, "DUPLICADO")
    db.refresh(registro)
    return registro


def _aplicar(registro, alteracoes: dict) -> None:
    for campo, valor in alteracoes.items():
        setattr(registro, campo, valor.value if hasattr(valor, "value") else valor)


# Empresas -------------------------------------------------------------------

def listar_empresas(db: Session, status: str | None = None) -> list[Empresa]:
    consulta = select(Empresa).order_by(Empresa.razao_social)
    if status:
        consulta = consulta.where(Empresa.status == status)
    return list(db.execute(consulta).scalars().all())


def obter_empresa(db: Session, id_empresa: int, usuario: Usuario) -> Empresa:
    if usuario.perfil in (Perfil.VENDEDOR.value, Perfil.COMPRADOR.value) and usuario.id_empresa != id_empresa:
        raise AcessoNegado("Acesso permitido apenas à própria empresa")
    return obter(db, Empresa, id_empresa, "Empresa não encontrada")


def criar_empresa(db: Session, dados, admin: Usuario) -> Empresa:
    empresa = Empresa(**dados.model_dump(), data_cadastro=agora_utc(), status="ATIVA")
    empresa = _salvar(db, empresa, "CNPJ já cadastrado")
    registrar_log(db, admin, "CRIAR_EMPRESA", "empresa", empresa.id_empresa)
    db.commit()
    return empresa


def atualizar_empresa(db: Session, id_empresa: int, alteracoes: dict, usuario: Usuario) -> Empresa:
    empresa = obter_empresa(db, id_empresa, usuario)
    if usuario.perfil != Perfil.ADMINISTRADOR.value and "status" in alteracoes:
        raise AcessoNegado("Somente o administrador altera a situação da empresa")
    if (eh_visitante(usuario) and alteracoes.get("status") not in (None, StatusEmpresa.ATIVA.value, StatusEmpresa.ATIVA)
            and not empresa_de_visitante(db, id_empresa)):
        raise AcessoNegado("Visitantes não desativam as empresas-base da demonstração", "VISITANTE_PROTEGIDO")
    _aplicar(empresa, alteracoes)
    registrar_log(db, usuario, "ATUALIZAR_EMPRESA", "empresa", id_empresa,
                  {k: (v.value if hasattr(v, "value") else v) for k, v in alteracoes.items()})
    db.commit()
    db.refresh(empresa)
    return empresa


# Certificadoras -------------------------------------------------------------

def listar_certificadoras(db: Session, somente_ativas: bool = False) -> list[Certificadora]:
    consulta = select(Certificadora).order_by(Certificadora.nome)
    if somente_ativas:
        consulta = consulta.where(Certificadora.status == "ATIVA")
    return list(db.execute(consulta).scalars().all())


def criar_certificadora(db: Session, dados, admin: Usuario) -> Certificadora:
    cert = _salvar(db, Certificadora(**dados.model_dump(), data_cadastro=agora_utc(), status="ATIVA"),
                   "CNPJ ou licença já cadastrados")
    registrar_log(db, admin, "CRIAR_CERTIFICADORA", "certificadora", cert.id_certificadora)
    db.commit()
    return cert


def atualizar_certificadora(db: Session, id_cert: int, alteracoes: dict, admin: Usuario) -> Certificadora:
    cert = obter(db, Certificadora, id_cert, "Certificadora não encontrada")
    exigir_conta_de_visitante(admin)
    _aplicar(cert, alteracoes)
    registrar_log(db, admin, "ATUALIZAR_CERTIFICADORA", "certificadora", id_cert)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflito("Licença já cadastrada", "DUPLICADO")
    db.refresh(cert)
    return cert


# Metodologias ---------------------------------------------------------------

def listar_metodologias(db: Session, somente_ativas: bool = False) -> list[Metodologia]:
    consulta = select(Metodologia).order_by(Metodologia.nome, Metodologia.versao)
    if somente_ativas:
        consulta = consulta.where(Metodologia.ativo.is_(True))
    return list(db.execute(consulta).scalars().all())


def criar_metodologia(db: Session, dados, admin: Usuario) -> Metodologia:
    m = _salvar(db, Metodologia(**dados.model_dump(), ativo=True), "Metodologia com esse nome e versão já existe")
    registrar_log(db, admin, "CRIAR_METODOLOGIA", "metodologia", m.id_metodologia)
    db.commit()
    return m


def atualizar_metodologia(db: Session, id_met: int, alteracoes: dict, admin: Usuario) -> Metodologia:
    m = obter(db, Metodologia, id_met, "Metodologia não encontrada")
    exigir_conta_de_visitante(admin)
    _aplicar(m, alteracoes)
    registrar_log(db, admin, "ATUALIZAR_METODOLOGIA", "metodologia", id_met)
    db.commit()
    db.refresh(m)
    return m


# Contatos (endereço e telefone) de empresa ou certificadora -------------------

DONOS = {"empresa": "id_empresa", "certificadora": "id_certificadora"}


def _checar_dono(db: Session, dono: str, id_dono: int, usuario: Usuario) -> None:
    if dono == "empresa":
        obter_empresa(db, id_dono, usuario)
    else:
        obter(db, Certificadora, id_dono, "Certificadora não encontrada")
        if usuario.perfil == Perfil.CERTIFICADORA.value and usuario.id_certificadora != id_dono:
            raise AcessoNegado("Acesso permitido apenas à própria certificadora")


def listar_contatos(db: Session, dono: str, id_dono: int, usuario: Usuario) -> dict:
    _checar_dono(db, dono, id_dono, usuario)
    coluna = DONOS[dono]
    return {
        "enderecos": list(db.execute(select(Endereco).where(getattr(Endereco, coluna) == id_dono)).scalars().all()),
        "telefones": list(db.execute(select(Telefone).where(getattr(Telefone, coluna) == id_dono)).scalars().all()),
    }


def _pode_editar(dono: str, id_dono: int, usuario: Usuario) -> None:
    if usuario.perfil == Perfil.ADMINISTRADOR.value:
        return
    if dono == "empresa" and usuario.id_empresa == id_dono:
        return
    if dono == "certificadora" and usuario.id_certificadora == id_dono:
        return
    raise AcessoNegado("Sem permissão para alterar os contatos")


def adicionar_endereco(db: Session, dono: str, id_dono: int, dados, usuario: Usuario) -> Endereco:
    _checar_dono(db, dono, id_dono, usuario)
    _pode_editar(dono, id_dono, usuario)
    return _salvar(db, Endereco(**dados.model_dump(), **{DONOS[dono]: id_dono}), "Endereço duplicado")


def adicionar_telefone(db: Session, dono: str, id_dono: int, dados, usuario: Usuario) -> Telefone:
    _checar_dono(db, dono, id_dono, usuario)
    _pode_editar(dono, id_dono, usuario)
    return _salvar(db, Telefone(**dados.model_dump(), **{DONOS[dono]: id_dono}), "Telefone duplicado")
