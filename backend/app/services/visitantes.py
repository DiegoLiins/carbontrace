"""Acesso de visitante: cria um usuário próprio (e, se preciso, uma empresa) para quem escolhe um perfil na tela inicial."""

import random
import secrets
import threading
import time
from collections import defaultdict, deque

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.security import criar_token, hash_senha
from app.config import get_settings
from app.core.erros import AcessoNegado, LimiteExcedido, NaoEncontrado, RegraViolada
from app.models import Certificadora, Empresa, Perfil, StatusEmpresa, Usuario, agora_utc
from app.repositories import usuarios as repo
from app.services.logs import registrar_log

DOMINIO = "@visitante.carbontrace.app"
NOMES = {
    Perfil.ADMINISTRADOR: "Administrador", Perfil.VENDEDOR: "Vendedor", Perfil.COMPRADOR: "Comprador",
    Perfil.AUDITOR: "Auditor", Perfil.CERTIFICADORA: "Certificadora",
}
_criacoes: dict[str, deque] = defaultdict(deque)
_trava = threading.Lock()


def eh_visitante(usuario: Usuario | None) -> bool:
    return bool(usuario and usuario.email.endswith(DOMINIO))


def exigir_conta_de_visitante(ator: Usuario, alvo: Usuario | None = None) -> None:
    """Visitante com perfil Administrador não altera as contas-base da demonstração nem os cadastros compartilhados."""
    if eh_visitante(ator) and not eh_visitante(alvo):
        raise AcessoNegado("Visitantes não alteram as contas e cadastros-base da demonstração", "VISITANTE_PROTEGIDO")


def empresa_de_visitante(db: Session, id_empresa: int) -> bool:
    emails = db.scalars(select(Usuario.email).where(Usuario.id_empresa == id_empresa)).all()
    return bool(emails) and all(e.endswith(DOMINIO) for e in emails)


def limpar_limites() -> None:
    _criacoes.clear()


def _checar_limite(origem: str) -> None:
    s = get_settings()
    agora = time.monotonic()
    with _trava:
        fila = _criacoes[origem]
        while fila and agora - fila[0] > s.visitante_janela_segundos:
            fila.popleft()
        if len(fila) >= s.visitante_max_por_ip:
            raise LimiteExcedido("Muitos acessos de visitante a partir desta rede. Tente novamente em alguns minutos.")
        fila.append(agora)


def _digitos_verificadores(base: list[int], pesos: list[list[int]]) -> list[int]:
    numeros = list(base)
    for p in pesos:
        resto = sum(n * w for n, w in zip(numeros, p)) % 11
        numeros.append(0 if resto < 2 else 11 - resto)
    return numeros


def _cpf() -> str:
    base = [random.randint(0, 9) for _ in range(9)]
    return "".join(map(str, _digitos_verificadores(base, [list(range(10, 1, -1)), list(range(11, 1, -1))])))


def _cnpj() -> str:
    base = [random.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]
    pesos = [[5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]]
    return "".join(map(str, _digitos_verificadores(base, pesos)))


def _certificadora_compartilhada(db: Session) -> Certificadora:
    s = get_settings()
    cert = db.scalar(select(Certificadora).where(Certificadora.cnpj == s.visitante_cnpj_certificadora,
                                                 Certificadora.status == "ATIVA"))
    cert = cert or db.scalar(select(Certificadora).where(Certificadora.status == "ATIVA")
                             .order_by(Certificadora.id_certificadora).limit(1))
    if cert is None:
        raise RegraViolada("Nenhuma certificadora ativa para o acesso de visitante", "SEM_CERTIFICADORA")
    return cert


def _criar(db: Session, perfil: Perfil) -> Usuario:
    codigo = secrets.token_hex(3).upper()
    nome = f"Visitante {codigo}"
    id_empresa = id_certificadora = None
    if perfil in (Perfil.VENDEDOR, Perfil.COMPRADOR):
        sufixo = "Projetos Ambientais" if perfil == Perfil.VENDEDOR else "Indústria"
        empresa = Empresa(razao_social=f"[VISITANTE] {nome} {sufixo} Ltda.", nome_fantasia=f"{nome} ({NOMES[perfil]})",
                          cnpj=_cnpj(), data_cadastro=agora_utc(), status=StatusEmpresa.ATIVA.value)
        db.add(empresa)
        db.flush()
        id_empresa = empresa.id_empresa
    elif perfil == Perfil.CERTIFICADORA:
        id_certificadora = _certificadora_compartilhada(db).id_certificadora
    usuario = Usuario(id_perfil=repo.id_perfil(db, perfil.value), id_empresa=id_empresa,
                      id_certificadora=id_certificadora, nome=f"{nome} ({NOMES[perfil]})", cpf=_cpf(),
                      email=f"{perfil.value.lower()}.{codigo.lower()}{DOMINIO}",
                      senha_hash=hash_senha(secrets.token_urlsafe(24)), ativo=True, criado_em=agora_utc())
    db.add(usuario)
    db.flush()
    return usuario


def entrar(db: Session, perfil: Perfil, origem: str) -> tuple[str, Usuario]:
    """Cria a conta do visitante e devolve (token, usuário). As permissões são as do perfil escolhido."""
    if not get_settings().login_visitante:
        raise NaoEncontrado("Acesso de visitante desativado")
    _checar_limite(origem)
    for tentativa in range(3):
        try:
            usuario = _criar(db, perfil)
            break
        except IntegrityError:
            db.rollback()
            if tentativa == 2:
                raise
    registrar_log(db, usuario, "CRIAR_VISITANTE", "usuario", usuario.id_usuario,
                  {"perfil": perfil.value, "id_empresa": usuario.id_empresa}, origem)
    log = registrar_log(db, usuario, "LOGIN", "usuario", usuario.id_usuario, {"visitante": True}, origem)
    db.commit()
    return criar_token(usuario.id_usuario, perfil.value, log.id_log), repo.buscar_por_id(db, usuario.id_usuario)
