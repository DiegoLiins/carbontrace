"""Acesso de avaliador (simpósio): qualquer e-mail e senha criam, no primeiro acesso, um Comprador na empresa compradora
fictícia compartilhada. Nos acessos seguintes, o mesmo e-mail e senha fazem o login normal."""

import random
import threading
import time
from collections import defaultdict, deque

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.security import criar_token, hash_senha
from app.config import get_settings
from app.core.erros import LimiteExcedido, NaoEncontrado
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


def _nome(email: str) -> str:
    local = email.split("@")[0].replace(".", " ").replace("_", " ").strip() or "avaliador"
    return f"Avaliador {local.title()}"[:150]


def entrar(db: Session, email: str, senha: str, origem: str) -> tuple[str, Usuario]:
    """Primeiro acesso: cria o Comprador do avaliador. Depois: login normal (senha conferida, limite de tentativas)."""
    if not get_settings().login_avaliador:
        raise NaoEncontrado("Acesso de avaliador desativado")
    email = email.lower()
    if repo.buscar_por_email(db, email) is not None:
        return autenticacao.autenticar(db, email, senha, origem)
    _checar_limite(origem)
    for tentativa in range(3):
        try:
            empresa = empresa_dos_avaliadores(db)
            usuario = Usuario(id_perfil=repo.id_perfil(db, Perfil.COMPRADOR.value), id_empresa=empresa.id_empresa,
                              nome=_nome(email), cpf=cpf_ficticio(), email=email, senha_hash=hash_senha(senha),
                              ativo=True, criado_em=agora_utc())
            db.add(usuario)
            db.flush()
            break
        except IntegrityError:
            db.rollback()
            if repo.buscar_por_email(db, email) is not None:
                return autenticacao.autenticar(db, email, senha, origem)
            if tentativa == 2:
                raise
    registrar_log(db, usuario, "CRIAR_AVALIADOR", "usuario", usuario.id_usuario, {"id_empresa": empresa.id_empresa}, origem)
    log = registrar_log(db, usuario, "LOGIN", "usuario", usuario.id_usuario, {"avaliador": True}, origem)
    db.commit()
    return criar_token(usuario.id_usuario, Perfil.COMPRADOR.value, log.id_log), repo.buscar_por_id(db, usuario.id_usuario)
