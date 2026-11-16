"""Métricas em memória da API (zeram ao reiniciar): rotas, tempos de resposta e falhas de conexão com o banco."""

import logging
import statistics
import threading
import time
from collections import deque
from datetime import datetime, timezone

from sqlalchemy import event
from sqlalchemy.pool import Pool

logger = logging.getLogger("carbontrace.monitoramento")
AMOSTRAS_POR_ROTA = 500


def _agora() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


class Monitor:
    def __init__(self) -> None:
        self._trava = threading.Lock()
        self.reiniciar()

    def reiniciar(self) -> None:
        with self._trava:
            self.iniciado_em = _agora()
            self._inicio = time.monotonic()
            self._rotas: dict[tuple[str, str], dict] = {}
            self.banco = {"estado": "desconhecido", "falhas_conexao": 0, "ultima_falha": None, "ultimo_erro": None,
                          "ultima_recuperacao": None}

    def registrar_requisicao(self, metodo: str, rota: str, status: int, ms: float) -> None:
        with self._trava:
            r = self._rotas.setdefault((metodo, rota), {"chamadas": 0, "erros_4xx": 0, "erros_5xx": 0,
                                                        "tempos": deque(maxlen=AMOSTRAS_POR_ROTA)})
            r["chamadas"] += 1
            r["erros_4xx"] += 400 <= status < 500
            r["erros_5xx"] += status >= 500
            r["tempos"].append(ms)

    def falha_banco(self, motivo: str) -> None:
        with self._trava:
            caiu = self.banco["estado"] != "indisponivel"
            self.banco.update(estado="indisponivel", ultima_falha=_agora(), ultimo_erro=motivo[:200])
            self.banco["falhas_conexao"] += 1
        if caiu:
            logger.error("Banco de dados indisponível: %s", motivo[:200], extra={"evento": "BANCO_INDISPONIVEL"})

    def banco_ok(self) -> None:
        with self._trava:
            voltou = self.banco["estado"] == "indisponivel"
            self.banco["estado"] = "ok"
            if voltou:
                self.banco["ultima_recuperacao"] = _agora()
        if voltou:
            logger.info("Conexão com o banco de dados restabelecida", extra={"evento": "BANCO_RECUPERADO"})

    def resumo(self) -> dict:
        with self._trava:
            rotas = []
            for (metodo, rota), r in self._rotas.items():
                t = sorted(r["tempos"])
                p95 = t[min(len(t) - 1, int(round(0.95 * (len(t) - 1))))] if t else 0.0
                rotas.append({"metodo": metodo, "rota": rota, "chamadas": r["chamadas"], "erros_4xx": r["erros_4xx"],
                              "erros_5xx": r["erros_5xx"], "ms_mediana": round(statistics.median(t), 1) if t else 0.0,
                              "ms_p95": round(p95, 1), "ms_max": round(t[-1], 1) if t else 0.0,
                              "ms_media": round(sum(t) / len(t), 1) if t else 0.0, "amostras": len(t)})
            return {"iniciado_em": self.iniciado_em, "tempo_no_ar_s": int(time.monotonic() - self._inicio),
                    "requisicoes": sum(r["chamadas"] for r in rotas),
                    "erros_5xx": sum(r["erros_5xx"] for r in rotas),
                    "rotas": sorted(rotas, key=lambda r: (-r["ms_p95"], r["rota"])), "banco": dict(self.banco)}


monitor = Monitor()


@event.listens_for(Pool, "connect")
def _conexao_aberta(*_):
    """Cada conexão nova com o MySQL indica que o banco responde (detecta a volta após uma queda)."""
    monitor.banco_ok()
