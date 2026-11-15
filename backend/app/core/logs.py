import logging
import time
import uuid

from fastapi import Request

logger = logging.getLogger("carbontrace")
logger_http = logging.getLogger("carbontrace.http")


def configurar_logs(nivel: str) -> None:
    raiz = logging.getLogger("carbontrace")
    raiz.setLevel(nivel.upper())
    if not raiz.handlers:
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        raiz.addHandler(h)
        raiz.propagate = False


async def registrar_requisicao(request: Request, call_next):
    """Uma linha por requisição: método, caminho (sem query string), status e duração. Nunca registra cabeçalhos ou corpo."""
    id_req = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    id_req = "".join(c for c in id_req if c.isalnum() or c in "-_")[:64] or uuid.uuid4().hex[:12]
    inicio = time.perf_counter()
    try:
        resposta = await call_next(request)
    except Exception:
        logger_http.exception("id=%s %s %s 500", id_req, request.method, request.url.path)
        raise
    ms = (time.perf_counter() - inicio) * 1000
    nivel = logging.ERROR if resposta.status_code >= 500 else logging.WARNING if resposta.status_code >= 400 else logging.INFO
    logger_http.log(nivel, "id=%s %s %s %s %.1fms", id_req, request.method, request.url.path, resposta.status_code, ms)
    resposta.headers["X-Request-ID"] = id_req
    return resposta
