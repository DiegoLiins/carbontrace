import json
import logging
import time
import uuid
from datetime import datetime, timezone

from fastapi import Request

from app.core.monitoramento import monitor

logger = logging.getLogger("carbontrace")
logger_http = logging.getLogger("carbontrace.http")
CAMPOS_EXTRAS = ("id_requisicao", "metodo", "rota", "caminho", "status", "duracao_ms", "evento", "codigo")


class FormatoJson(logging.Formatter):
    """Uma linha JSON por evento (logs estruturados)."""

    def format(self, registro: logging.LogRecord) -> str:
        dados = {"data_hora": datetime.fromtimestamp(registro.created, timezone.utc).isoformat(timespec="milliseconds"),
                 "nivel": registro.levelname, "logger": registro.name, "mensagem": registro.getMessage()}
        dados.update({c: getattr(registro, c) for c in CAMPOS_EXTRAS if hasattr(registro, c)})
        if registro.exc_info:
            dados["erro"] = self.formatException(registro.exc_info)
        return json.dumps(dados, ensure_ascii=False, default=str)


def configurar_logs(nivel: str, formato: str = "texto") -> None:
    raiz = logging.getLogger("carbontrace")
    raiz.setLevel(nivel.upper())
    if not raiz.handlers:
        h = logging.StreamHandler()
        raiz.addHandler(h)
        raiz.propagate = False
    for h in raiz.handlers:
        h.setFormatter(FormatoJson() if formato == "json" else logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))


def _rota(request: Request) -> str:
    """Modelo da rota (ex.: /api/projetos/{id_projeto}), para agrupar sem explodir por id."""
    modelo = getattr(request.scope.get("route"), "path", None)
    if not modelo:
        return "(rota inexistente)"
    # Rotas de routers incluídos com prefix="/api" podem vir sem o prefixo.
    if request.url.path.startswith("/api/") and not modelo.startswith("/api"):
        modelo = "/api" + modelo
    return modelo


async def registrar_requisicao(request: Request, call_next):
    """Uma linha por requisição: método, caminho (sem query string), status e duração. Nunca registra cabeçalhos ou corpo."""
    id_req = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    id_req = "".join(c for c in id_req if c.isalnum() or c in "-_")[:64] or uuid.uuid4().hex[:12]
    request.state.id_requisicao = id_req
    inicio = time.perf_counter()
    try:
        resposta = await call_next(request)
    except Exception:
        ms = (time.perf_counter() - inicio) * 1000
        monitor.registrar_requisicao(request.method, _rota(request), 500, ms)
        logger_http.exception("id=%s %s %s 500", id_req, request.method, request.url.path,
                              extra={"id_requisicao": id_req, "metodo": request.method, "rota": _rota(request),
                                     "caminho": request.url.path, "status": 500, "duracao_ms": round(ms, 1)})
        raise
    ms = (time.perf_counter() - inicio) * 1000
    rota = _rota(request)
    monitor.registrar_requisicao(request.method, rota, resposta.status_code, ms)
    nivel = logging.ERROR if resposta.status_code >= 500 else logging.WARNING if resposta.status_code >= 400 else logging.INFO
    logger_http.log(nivel, "id=%s %s %s %s %.1fms", id_req, request.method, request.url.path, resposta.status_code, ms,
                    extra={"id_requisicao": id_req, "metodo": request.method, "rota": rota, "caminho": request.url.path,
                           "status": resposta.status_code, "duracao_ms": round(ms, 1)})
    resposta.headers["X-Request-ID"] = id_req
    resposta.headers["X-Response-Time"] = f"{ms:.1f}ms"
    return resposta
