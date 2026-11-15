import threading
import time
from collections import defaultdict, deque

from sqlalchemy.orm import Session

from app.auth.security import criar_token, hash_senha, verificar_senha
from app.config import get_settings
from app.core.erros import LimiteExcedido, NaoAutenticado
from app.models import Usuario
from app.repositories.usuarios import buscar_por_email
from app.services.logs import registrar_log

_tentativas: dict[str, deque] = defaultdict(deque)
_LIMITE_CHAVES = 10_000
_trava_limpeza = threading.Lock()
# Hash fixo para equalizar o tempo de resposta quando o e-mail não existe.
_HASH_FICTICIO = hash_senha("senha-ficticia-para-tempo-constante")


def _descartar_expiradas(agora: float, janela: int) -> None:
    with _trava_limpeza:
        for chave, fila in list(_tentativas.items()):
            if not fila or agora - fila[-1] > janela:
                _tentativas.pop(chave, None)


def _checar_limite(chave: str) -> None:
    s = get_settings()
    agora = time.monotonic()
    if len(_tentativas) >= _LIMITE_CHAVES:
        _descartar_expiradas(agora, s.login_janela_segundos)
    fila = _tentativas[chave]
    while fila and agora - fila[0] > s.login_janela_segundos:
        fila.popleft()
    if len(fila) >= s.login_max_tentativas:
        raise LimiteExcedido("Muitas tentativas de login. Tente novamente mais tarde.")


def limpar_tentativas() -> None:
    _tentativas.clear()


def autenticar(db: Session, email: str, senha: str, origem: str) -> tuple[str, Usuario]:
    """Valida credenciais com limite de tentativas por origem+e-mail. Retorna (token, usuário)."""
    chave = f"{origem}:{email.lower()}"
    _checar_limite(chave)
    # A tentativa é contada antes da verificação para que requisições concorrentes não excedam o limite.
    instante = time.monotonic()
    _tentativas[chave].append(instante)
    try:
        usuario = buscar_por_email(db, email)
    except Exception:
        # Falha de infraestrutura (ex.: banco indisponível) não conta como tentativa de credencial.
        if instante in _tentativas[chave]:
            _tentativas[chave].remove(instante)
        raise
    senha_ok = verificar_senha(senha, usuario.senha_hash if usuario else _HASH_FICTICIO)
    if not usuario or not senha_ok or not usuario.ativo:
        registrar_log(db, None, "LOGIN_FALHA", "usuario", usuario.id_usuario if usuario else None,
                      {"email": email.lower()[:150]}, origem)
        db.commit()
        raise NaoAutenticado("E-mail ou senha inválidos", "CREDENCIAIS_INVALIDAS")
    _tentativas.pop(chave, None)
    log = registrar_log(db, usuario, "LOGIN", "usuario", usuario.id_usuario, None, origem)
    db.commit()
    return criar_token(usuario.id_usuario, usuario.perfil, log.id_log), usuario


def encerrar_sessoes(db: Session, usuario: Usuario, ip: str | None) -> None:
    """Logout: o registro LOGOUT revoga todos os tokens do usuário emitidos antes dele (todos os aparelhos)."""
    registrar_log(db, usuario, "LOGOUT", "usuario", usuario.id_usuario, None, ip)
    db.commit()
