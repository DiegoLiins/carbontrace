from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.security import hash_senha
from app.core.erros import AcessoNegado, Conflito, NaoEncontrado, RegraViolada
from app.models import Certificadora, Empresa, Perfil, PerfilAcesso, StatusEmpresa, Usuario, agora_utc
from app.repositories import usuarios as repo
from app.repositories.comum import obter
from app.services.logs import registrar_log

PERFIS_AUTOCADASTRO = {Perfil.VENDEDOR, Perfil.COMPRADOR}
PERFIS_EMPRESA = {Perfil.VENDEDOR, Perfil.COMPRADOR}


def _conflito_unico(exc: IntegrityError) -> Conflito:
    msg = str(exc.orig)
    if "uk_usuario_email" in msg:
        return Conflito("E-mail já cadastrado", "EMAIL_DUPLICADO")
    if "uk_usuario_cpf" in msg:
        return Conflito("CPF já cadastrado", "CPF_DUPLICADO")
    if "uk_empresa_cnpj" in msg:
        return Conflito("CNPJ de empresa já cadastrado. Peça ao administrador para vincular seu usuário.", "CNPJ_DUPLICADO")
    return Conflito("Registro duplicado", "DUPLICADO")


def _validar_vinculo(db: Session, perfil: Perfil, id_empresa: int | None, id_certificadora: int | None) -> None:
    """Vendedor/Comprador pertencem a uma empresa; Certificadora a uma certificadora; os demais a nenhuma."""
    if perfil in PERFIS_EMPRESA:
        if id_empresa is None or id_certificadora is not None:
            raise RegraViolada("Vendedores e compradores devem ser vinculados a uma empresa")
        obter(db, Empresa, id_empresa, "Empresa não encontrada")
    elif perfil == Perfil.CERTIFICADORA:
        if id_certificadora is None or id_empresa is not None:
            raise RegraViolada("Usuários do perfil Certificadora devem ser vinculados a uma certificadora")
        obter(db, Certificadora, id_certificadora, "Certificadora não encontrada")
    elif id_empresa is not None or id_certificadora is not None:
        raise RegraViolada("Administradores e auditores não são vinculados a empresa ou certificadora")


def listar(db: Session, perfil: Perfil | None = None) -> list[Usuario]:
    consulta = select(Usuario).order_by(Usuario.id_usuario)
    if perfil:
        consulta = consulta.join(PerfilAcesso).where(PerfilAcesso.nome == perfil.value)
    return list(db.execute(consulta).unique().scalars().all())


def _novo_usuario(db: Session, dados, perfil: Perfil, id_empresa: int | None, id_certificadora: int | None) -> Usuario:
    return Usuario(
        id_perfil=repo.id_perfil(db, perfil.value), id_empresa=id_empresa, id_certificadora=id_certificadora,
        nome=dados.nome.strip(), cpf=dados.cpf, email=dados.email.lower(), senha_hash=hash_senha(dados.senha),
        ativo=True, criado_em=agora_utc(),
    )


def criar(db: Session, dados, admin: Usuario) -> Usuario:
    """RF01 — Administrador cria usuário de qualquer perfil, com o vínculo adequado."""
    _validar_vinculo(db, dados.perfil, dados.id_empresa, dados.id_certificadora)
    usuario = _novo_usuario(db, dados, dados.perfil, dados.id_empresa, dados.id_certificadora)
    db.add(usuario)
    try:
        db.flush()
        registrar_log(db, admin, "CRIAR_USUARIO", "usuario", usuario.id_usuario, {"perfil": dados.perfil.value})
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflito_unico(exc)
    return repo.buscar_por_id(db, usuario.id_usuario)


def registrar(db: Session, dados, ip: str | None = None) -> Usuario:
    """RF01 — Autocadastro de Vendedor/Comprador; cria a empresa com status PENDENTE."""
    if dados.perfil not in PERFIS_AUTOCADASTRO:
        raise AcessoNegado("Autocadastro permitido apenas para Vendedor ou Comprador")
    e = dados.empresa
    empresa = Empresa(razao_social=e.razao_social.strip(), nome_fantasia=e.nome_fantasia, cnpj=e.cnpj,
                      email=e.email.lower() if e.email else None, data_cadastro=agora_utc(),
                      status=StatusEmpresa.PENDENTE.value)
    db.add(empresa)
    try:
        db.flush()
        usuario = _novo_usuario(db, dados, dados.perfil, empresa.id_empresa, None)
        db.add(usuario)
        db.flush()
        registrar_log(db, usuario, "AUTOCADASTRO", "usuario", usuario.id_usuario,
                      {"perfil": dados.perfil.value, "id_empresa": empresa.id_empresa}, ip)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _conflito_unico(exc)
    return repo.buscar_por_id(db, usuario.id_usuario)


def atualizar(db: Session, id_usuario: int, admin: Usuario, alteracoes: dict) -> Usuario:
    usuario = obter(db, Usuario, id_usuario, "Usuário não encontrado")
    from app.services.visitantes import exigir_conta_de_visitante

    exigir_conta_de_visitante(admin, usuario)
    perfil = alteracoes.get("perfil") or Perfil(usuario.perfil)
    if usuario.id_usuario == admin.id_usuario and (alteracoes.get("ativo") is False or perfil != Perfil.ADMINISTRADOR):
        raise RegraViolada("Não é possível rebaixar ou desativar a si mesmo")
    id_empresa = alteracoes.get("id_empresa", usuario.id_empresa) if perfil in PERFIS_EMPRESA else None
    id_certificadora = alteracoes.get("id_certificadora", usuario.id_certificadora) if perfil == Perfil.CERTIFICADORA else None
    _validar_vinculo(db, perfil, id_empresa, id_certificadora)
    if "nome" in alteracoes:
        usuario.nome = alteracoes["nome"].strip()
    if "ativo" in alteracoes:
        usuario.ativo = alteracoes["ativo"]
    usuario.id_perfil = repo.id_perfil(db, perfil.value)
    usuario.id_empresa, usuario.id_certificadora = id_empresa, id_certificadora
    registrar_log(db, admin, "ATUALIZAR_USUARIO", "usuario", id_usuario,
                  {k: (v.value if hasattr(v, "value") else v) for k, v in alteracoes.items()})
    db.commit()
    db.expire(usuario)
    return repo.buscar_por_id(db, id_usuario)


def exigir_empresa_ativa(usuario: Usuario) -> Empresa:
    if usuario.empresa is None:
        raise AcessoNegado("Usuário sem empresa vinculada")
    if usuario.empresa.status != StatusEmpresa.ATIVA.value:
        raise RegraViolada("A empresa precisa estar ATIVA (aguarde a aprovação do administrador)", "EMPRESA_INATIVA")
    return usuario.empresa


def obter_usuario(db: Session, id_usuario: int) -> Usuario:
    usuario = repo.buscar_por_id(db, id_usuario)
    if not usuario:
        raise NaoEncontrado("Usuário não encontrado")
    return usuario
