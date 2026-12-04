"""Acesso de avaliador (simpósio): o avaliador escolhe um login nome.sobrenome (o domínio é fixo) e uma senha. No primeiro
acesso, cria um Comprador na empresa compradora fictícia compartilhada. Nos seguintes, o mesmo login e senha fazem o login
normal; um login já usado com outra senha é recusado, para que dois avaliadores nunca dividam a mesma conta."""

import random
import re
import threading
import time
import unicodedata
from collections import defaultdict, deque

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.security import criar_token, hash_senha
from app.config import get_settings
from app.core.erros import Conflito, LimiteExcedido, NaoAutenticado, NaoEncontrado, RegraViolada
from app.models import Empresa, Perfil, StatusEmpresa, Usuario, agora_utc
from app.repositories import usuarios as repo
from app.services import autenticacao
from app.services.logs import registrar_log

_criacoes: dict[str, deque] = defaultdict(deque)
_trava = threading.Lock()


def limpar_limites() -> None:
    with _trava:
        _criacoes.clear()


def _checar_limite(origem: str) -> None:
    s = get_settings()
    agora = time.monotonic()
    with _trava:
        fila = _criacoes[origem]
        while fila and agora - fila[0] > s.avaliador_janela_segundos:
            fila.popleft()
        if len(fila) >= s.avaliador_max_por_ip:
            raise LimiteExcedido("Muitas contas de avaliador criadas a partir desta rede. Tente novamente em alguns minutos.")
        fila.append(agora)


def _digitos_verificadores(base: list[int], pesos: list[list[int]]) -> list[int]:
    for p in pesos:
        resto = sum(d * w for d, w in zip(base, p)) % 11
        base = base + [0 if resto < 2 else 11 - resto]
    return base


def cpf_ficticio() -> str:
    base = [random.randint(0, 9) for _ in range(9)]
    return "".join(map(str, _digitos_verificadores(base, [list(range(10, 1, -1)), list(range(11, 1, -1))])))


def cnpj_ficticio() -> str:
    base = [random.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]
    pesos = [[5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]]
    return "".join(map(str, _digitos_verificadores(base, pesos)))


def empresa_dos_avaliadores(db: Session) -> Empresa:
    s = get_settings()
    empresa = db.scalar(select(Empresa).where(Empresa.cnpj == s.avaliador_cnpj_empresa))
    if empresa is None:
        empresa = Empresa(razao_social=s.avaliador_razao_social, nome_fantasia="Empresa dos Avaliadores",
                          cnpj=s.avaliador_cnpj_empresa, data_cadastro=agora_utc(), status=StatusEmpresa.ATIVA.value)
        db.add(empresa)
        db.flush()
    return empresa


_LOGIN = re.compile(r"^[a-z]+[0-9]*(\.[a-z]+[0-9]*)+$")


def normalizar_login(login: str) -> str:
    """'Ana Silva', 'ana.silva' e 'Ána  Silva' viram 'ana.silva'. Exige nome e sobrenome."""
    sem_acento = unicodedata.normalize("NFKD", login).encode("ascii", "ignore").decode()
    valor = re.sub(r"[\s_\-.]+", ".", sem_acento.strip().lower()).strip(".")
    if not _LOGIN.match(valor):
        raise RegraViolada("Digite nome e sobrenome, por exemplo ana.silva (só letras, sem acentos)", "LOGIN_INVALIDO")
    return valor


def _nome(login: str) -> str:
    return " ".join(p.capitalize() for p in re.sub(r"[0-9]", "", login).split("."))[:150]


def _login_existente(db: Session, email: str, senha: str, origem: str) -> tuple[str, Usuario]:
    try:
        return autenticacao.autenticar(db, email, senha, origem)
    except NaoAutenticado:
        login = email.split("@")[0]
        raise Conflito(f"O login {login} já está em uso. Se for seu, confira a senha; "
                       f"se não, acrescente um número (ex.: {login}2).", "LOGIN_EM_USO") from None


def entrar(db: Session, login: str, senha: str, origem: str) -> tuple[str, Usuario]:
    """Primeiro acesso: cria o Comprador do avaliador. Depois: login normal (senha conferida, limite de tentativas)."""
    if not get_settings().login_avaliador:
        raise NaoEncontrado("Acesso de avaliador desativado")
    login = normalizar_login(login)
    email = f"{login}@{get_settings().avaliador_dominio}"
    if repo.buscar_por_email(db, email) is not None:
        return _login_existente(db, email, senha, origem)
    _checar_limite(origem)
    for tentativa in range(3):
        try:
            empresa = empresa_dos_avaliadores(db)
            usuario = Usuario(id_perfil=repo.id_perfil(db, Perfil.COMPRADOR.value), id_empresa=empresa.id_empresa,
                              nome=_nome(login), cpf=cpf_ficticio(), email=email, senha_hash=hash_senha(senha),
                              ativo=True, criado_em=agora_utc())
            db.add(usuario)
            db.flush()
            break
        except IntegrityError:
            db.rollback()
            if repo.buscar_por_email(db, email) is not None:
                return _login_existente(db, email, senha, origem)
            if tentativa == 2:
                raise
    registrar_log(db, usuario, "CRIAR_AVALIADOR", "usuario", usuario.id_usuario, {"id_empresa": empresa.id_empresa}, origem)
    log = registrar_log(db, usuario, "LOGIN", "usuario", usuario.id_usuario, {"avaliador": True}, origem)
    db.commit()
    return criar_token(usuario.id_usuario, Perfil.COMPRADOR.value, log.id_log), repo.buscar_por_id(db, usuario.id_usuario)
