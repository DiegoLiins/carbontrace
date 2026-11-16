"""Prompt 15 — Indisponibilidade, reconexão, health checks, logs estruturados, monitoramento e validação pós-restauração."""

import io
import json
import logging

from fastapi.testclient import TestClient

from app import verificar_restauracao
from app.core import database
from app.core.logs import FormatoJson
from app.core.monitoramento import monitor
from app.main import app
from tests.conftest import APP_USER, executar, conectar
from tests.test_conexao import _engine, usar_engine  # noqa: F401


def _admin(client):
    r = client.post("/api/auth/login", json={"email": "admin@carbontrace.com", "senha": "Admin@12345"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_logs_estruturados_em_json(client):
    saida = io.StringIO()
    h = logging.StreamHandler(saida)
    h.setFormatter(FormatoJson())
    log = logging.getLogger("carbontrace")
    log.addHandler(h)
    try:
        r = client.get("/api/creditos?busca=secreto", headers={"Authorization": "Bearer token-sigiloso", "X-Request-ID": "req-json"})
    finally:
        log.removeHandler(h)
    linhas = [json.loads(linha) for linha in saida.getvalue().splitlines()]
    evento = next(e for e in linhas if e.get("id_requisicao") == "req-json")
    assert evento["rota"] == "/api/creditos" and evento["status"] == 401 and evento["nivel"] == "WARNING"
    assert isinstance(evento["duracao_ms"], float) and evento["data_hora"].endswith("+00:00")
    assert "token-sigiloso" not in saida.getvalue() and "secreto" not in saida.getvalue()
    assert r.headers["X-Response-Time"].endswith("ms")


def test_erro_inesperado_responde_json_com_id(monkeypatch, cenario):
    from app.services import relatorios

    monkeypatch.setattr(relatorios, "dashboard", lambda *_: 1 / 0)
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/api/dashboard", headers={**cenario["comprador"]["headers"], "X-Request-ID": "req-500"})
    assert r.status_code == 500
    assert r.json() == {"detail": "Erro interno. Informe o identificador ao suporte.", "codigo": "ERRO_INTERNO",
                        "id_requisicao": "req-500"}
    assert "ZeroDivision" not in r.text


def test_monitoramento_das_rotas(client, cenario):
    monitor.reiniciar()
    pid = cenario["projeto"]["id_projeto"]
    for _ in range(3):
        client.get(f"/api/projetos/{pid}", headers=cenario["vendedor"]["headers"])
    client.get("/api/projetos/999999", headers=cenario["vendedor"]["headers"])
    client.get("/api/nao-existe")
    m = client.get("/api/monitoramento", headers=_admin(client)).json()
    rota = next(r for r in m["rotas"] if r["rota"] == "/api/projetos/{id_projeto}" and r["metodo"] == "GET")
    assert rota["chamadas"] == 4 and rota["erros_4xx"] == 1 and rota["ms_p95"] >= rota["ms_mediana"] > 0
    assert any(r["rota"] == "(rota inexistente)" for r in m["rotas"])
    assert m["banco"]["conectado"] is True and m["banco"]["pool"]["tamanho"] >= 1
    assert client.get("/api/monitoramento", headers=cenario["vendedor"]["headers"]).status_code == 403


def test_health_pronto_e_falha_de_conexao(client, monkeypatch, caplog):
    monitor.reiniciar()
    assert client.get("/api/health/pronto").json()["pronto"] is True
    fora = _engine(porta=1)
    monkeypatch.setattr(database, "engine", fora)
    with caplog.at_level(logging.INFO, logger="carbontrace.monitoramento"):
        logging.getLogger("carbontrace").addHandler(caplog.handler)
        try:
            r = client.get("/api/health/pronto")
            assert r.status_code == 503 and r.json() == {"pronto": False, "banco": "indisponivel", "latencia_ms": None}
            assert client.get("/api/health").status_code == 200
            assert monitor.banco["estado"] == "indisponivel" and monitor.banco["falhas_conexao"] == 2
            monkeypatch.undo()
            assert client.get("/api/health/pronto").status_code == 200
        finally:
            logging.getLogger("carbontrace").removeHandler(caplog.handler)
    fora.dispose()
    textos = [r.getMessage() for r in caplog.records if r.name == "carbontrace.monitoramento"]
    assert textos.count(next(t for t in textos if t.startswith("Banco de dados indisponível"))) == 1
    assert "Conexão com o banco de dados restabelecida" in textos and monitor.banco["ultima_recuperacao"]


def test_api_recupera_apos_queda_das_conexoes(client, cenario):
    """Encerra no MySQL todas as conexões da aplicação (como num restart do banco) e a próxima requisição funciona."""
    h = cenario["vendedor"]["headers"]
    assert client.get("/api/projetos", headers=h).status_code == 200
    with conectar() as conn, conn.cursor() as cur:
        cur.execute("SELECT id FROM information_schema.processlist WHERE user = %s", (APP_USER,))
        ids = [r[0] for r in cur.fetchall()]
        for i in ids:
            cur.execute(f"KILL {int(i)}")
    assert ids
    for _ in range(3):
        assert client.get("/api/projetos", headers=h).status_code == 200
    assert client.get("/api/health/pronto").status_code == 200


def test_banco_fora_responde_503_e_volta(client, cenario, usar_engine):  # noqa: F811
    usar_engine(_engine(porta=1))
    r = client.get("/api/projetos", headers=cenario["vendedor"]["headers"])
    assert r.status_code == 503 and r.json()["codigo"] == "BANCO_INDISPONIVEL"
    app.dependency_overrides.clear()
    assert client.get("/api/projetos", headers=cenario["vendedor"]["headers"]).status_code == 200


def test_validacao_apos_restauracao(client, cenario, capsys):
    from tests.conftest import auditar, comprar

    t = comprar(client, cenario, "10").json()
    auditar(client, cenario, t["id_transacao"])
    assert verificar_restauracao.main([]) == 0
    saida = capsys.readouterr().out
    assert "APLICAÇÃO VALIDADA" in saida and "[OK] hash" in saida
    executar("UPDATE carteira_credito SET quantidade_disponivel = quantidade_disponivel + 1000 WHERE id_empresa = %s",
             cenario["comprador"]["id_empresa"])
    assert verificar_restauracao.main(["--json"]) == 1
    r = json.loads(capsys.readouterr().out)
    falhas = {e["etapa"] for e in r["etapas"] if not e["ok"]}
    assert falhas == {"CARTEIRA_ACIMA_DO_EMITIDO"}
