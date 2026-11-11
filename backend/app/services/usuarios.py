from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.security import hash_senha
from app.core.erros import AcessoNegado, Conflito, NaoEncontrado, RegraViolada
from app.models import Perfil, Usuario
from app.repositories import usuarios as repo

PERFIS_AUTOCADASTRO = {Perfil.VENDEDOR, Perfil.COMPRADOR}


def listar(db: Session, perfil: Perfil | None = None) -> list[Usuario]:
    consulta = select(Usuario).order_by(Usuario.id)
    if perfil:
        consulta = consulta.where(Usuario.perfil == perfil.value)
    return list(db.execute(consulta).scalars().all())


def criar(db: Session, nome: str, email: str, senha: str, perfil: Perfil) -> Usuario:
    """RF01 — Cria usuário com senha em bcrypt. E-mail duplicado → Conflito."""
    usuario = Usuario(nome=nome.strip(), email=email.lower(), senha_hash=hash_senha(senha), perfil=perfil.value, ativo=True)
    db.add(usuario)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflito("E-mail já cadastrado", "EMAIL_DUPLICADO")
    db.refresh(usuario)
    return usuario


def registrar(db: Session, nome: str, email: str, senha: str, perfil: Perfil) -> Usuario:
    """RF01 — Autocadastro, restrito a Vendedor e Comprador."""
    if perfil not in PERFIS_AUTOCADASTRO:
        raise AcessoNegado("Autocadastro permitido apenas para Vendedor ou Comprador")
    return criar(db, nome, email, senha, perfil)


def atualizar(db: Session, usuario_id: int, admin: Usuario, nome: str | None, perfil: Perfil | None, ativo: bool | None) -> Usuario:
    usuario = repo.buscar_por_id(db, usuario_id)
    if not usuario:
        raise NaoEncontrado("Usuário não encontrado")
    if usuario.id == admin.id and (ativo is False or (perfil and perfil != Perfil.ADMIN)):
        raise RegraViolada("Não é possível rebaixar ou desativar a si mesmo")
    if nome is not None:
        usuario.nome = nome.strip()
    if perfil is not None:
        usuario.perfil = perfil.value
    if ativo is not None:
        usuario.ativo = ativo
    db.commit()
    db.refresh(usuario)
    return usuario
