"""Prompt 13 — Revisão de segurança: SQL Injection, CORS, tokens, exposição de credenciais e configuração."""

import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config.settings import get_settings
from tests.conftest import SENHA, TEST_DB, conectar

RAIZ = Path(__file__).resolve().parents[2]
INJECOES = ["' OR '1'='1", "' OR 1=1 -- ", "%' UNION SELECT senha_hash FROM usuario -- ", "'; DROP TABLE usuario; --",
            "\\' OR \\'1\\'=\\'1", "1; SELECT SLEEP(5)"]


def contagens() -> dict:
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        saida = {}
        for tabela in ("usuario", "empresa", "projeto", "credito", "transacao", "log_auditoria"):
            cur.execute(f"SELECT COUNT(*) FROM {tabela}")
            saida[tabela] = cur.fetchone()[0]
        return saida


# SQL Injection ----------------------------------------------------------------

def test_sql_injection_em_busca_e_filtros(client, cenario):
    h = cenario["comprador"]["headers"]
    antes = {k: v for k, v in contagens().items() if k != "log_auditoria"}
    for carga in INJECOES:
        r = client.get("/api/projetos", headers=h, params={"busca": carga})
        assert r.status_code == 200 and r.json() == [], carga
        assert "$2b$" not in r.text
        r = client.get("/api/relatorios/ambiental", headers=h, params={"tipo": carga})
        assert r.status_code == 200 and r.json()["por_projeto"] == [], carga
        for rota, params in (("/api/creditos", {"situacao": carga}), ("/api/transacoes", {"status": carga}),
                             ("/api/relatorios/ambiental", {"data_inicio": carga}), ("/api/projetos", {"status": carga})):
            assert client.get(rota, headers=h, params=params).status_code == 422, (rota, carga)
        assert client.get(f"/api/projetos/{carga}", headers=h).status_code in (404, 422)
    assert {k: v for k, v in contagens().items() if k != "log_auditoria"} == antes


def test_sql_injection_no_login(client, fabrica):
    u = fabrica.usuario("VENDEDOR")
    """Nenhuma carga autentica; após 5 falhas o limite de tentativas também barra (429)."""
    codigos = []
    for carga in INJECOES:
        r = client.post("/api/auth/login", json={"email": u["email"], "senha": carga})
        codigos.append(r.status_code)
        assert r.status_code in (401, 429) and "access_token" not in r.text, carga
        r = client.post("/api/auth/login", json={"email": f"{u['email']}{carga}", "senha": SENHA})
        assert r.status_code in (401, 422, 429) and "access_token" not in r.text, carga
    assert codigos[0] == 401 and codigos[-1] == 429


def test_texto_malicioso_e_gravado_literalmente(client, cenario):
    v = cenario["vendedor"]
    nome = "Projeto '); DROP TABLE projeto; -- <script>alert(1)</script>"
    r = client.post("/api/projetos", headers=v["headers"], json={"nome": nome, "descricao": "' OR 1=1 --"})
    assert r.status_code == 201, r.text
    assert client.get(f"/api/projetos/{r.json()['id_projeto']}", headers=v["headers"]).json()["nome"] == nome
    assert contagens()["projeto"] >= 2


# CORS -------------------------------------------------------------------------

def test_cors_permite_so_origens_configuradas(client):
    permitida = get_settings().cors_origins_list[0]
    pre = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
    r = client.options("/api/auth/login", headers={"Origin": permitida, **pre})
    assert r.status_code == 200 and r.headers["access-control-allow-origin"] == permitida
    assert "access-control-allow-credentials" not in r.headers
    r = client.options("/api/auth/login", headers={"Origin": "https://site-malicioso.example", **pre})
    assert r.status_code == 400 and "access-control-allow-origin" not in r.headers
    r = client.get("/api/health", headers={"Origin": "https://site-malicioso.example"})
    assert "access-control-allow-origin" not in r.headers
    r = client.options("/api/auth/login", headers={"Origin": permitida, "Access-Control-Request-Method": "PUT"})
    assert r.status_code == 400
    r = client.options("/api/auth/login", headers={"Origin": permitida, "Access-Control-Request-Method": "POST",
                                                    "Access-Control-Request-Headers": "x-segredo"})
    assert r.status_code == 400


# Tokens -----------------------------------------------------------------------

def test_tratamento_de_tokens(client, fabrica):
    u = fabrica.usuario("VENDEDOR")
    token = u["headers"]["Authorization"].split()[1]
    s = get_settings()
    dados = jwt.decode(token, s.secret_key, algorithms=[s.jwt_algorithm])
    agora = datetime.now(timezone.utc)

    def com(payload, chave=s.secret_key):
        return {"Authorization": f"Bearer {jwt.encode(payload, chave, algorithm=s.jwt_algorithm)}"}

    assert client.get("/api/auth/me", headers=u["headers"]).status_code == 200
    expirado = com({**dados, "iat": agora - timedelta(hours=2), "exp": agora - timedelta(seconds=1)})
    assert client.get("/api/auth/me", headers=expirado).status_code == 401
    assert client.get("/api/auth/me", headers=com(dados, "outra-chave-" + "x" * 40)).status_code == 401
    assert client.get("/api/auth/me", headers=com({k: v for k, v in dados.items() if k != "exp"})).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": token}).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": f"Basic {token}"}).status_code == 401
    assert client.get(f"/api/auth/me?token={token}").status_code == 401
    adulterado = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {adulterado}"}).status_code == 401
    r = client.get("/api/auth/me")
    assert r.status_code == 401 and r.headers.get("www-authenticate") == "Bearer"
    assert timedelta(minutes=s.jwt_expiration_minutes - 1) <= \
        datetime.fromtimestamp(dados["exp"], timezone.utc) - datetime.fromtimestamp(dados["iat"], timezone.utc) \
        <= timedelta(minutes=s.jwt_expiration_minutes)


# Exposição de credenciais -----------------------------------------------------

def test_respostas_nunca_trazem_senha(client, cenario, fabrica):
    admin = client.post("/api/auth/login", json={"email": "admin@carbontrace.com", "senha": "Admin@12345"}).json()
    ha = {"Authorization": f"Bearer {admin['access_token']}"}
    v = cenario["vendedor"]
    respostas = [
        client.post("/api/auth/login", json={"email": v["email"], "senha": SENHA}),
        client.get("/api/auth/me", headers=v["headers"]),
        client.get("/api/usuarios", headers=ha),
        client.patch(f"/api/usuarios/{v['id']}", headers=ha, json={"nome": "[FICTÍCIO] Vendedor Renomeado"}),
        client.get(f"/api/projetos/{cenario['projeto']['id_projeto']}", headers=v["headers"]),
        client.get("/api/logs", headers=ha),
        client.post("/api/auth/registrar", json={
            "nome": "Pessoa Nova", "cpf": "52998224725", "email": "nova@teste.com", "senha": SENHA, "perfil": "COMPRADOR",
            "empresa": {"razao_social": "[FICTÍCIO] Nova", "cnpj": "11444777000161"}}),
    ]
    for r in respostas:
        assert r.status_code in (200, 201), r.text
        assert "$2b$" not in r.text and "senha_hash" not in r.text and SENHA not in r.text


def test_erro_interno_nao_vaza_detalhes(monkeypatch, client, cenario):
    from app.main import app
    from app.services import relatorios

    def falha(*_):
        raise RuntimeError("detalhe interno: senha=segredo123 host=10.0.0.5")

    monkeypatch.setattr(relatorios, "dashboard", falha)
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/api/dashboard", headers=cenario["comprador"]["headers"])
    assert r.status_code == 500
    assert "segredo123" not in r.text and "Traceback" not in r.text and "10.0.0.5" not in r.text


def test_repositorio_sem_segredos():
    arquivos = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout.split()
    assert not [a for a in arquivos if re.search(r"(^|/)\.env$|\.pem$|\.key$|id_rsa", a)]
    padroes = re.compile(r"BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|AKIA[0-9A-Z]{16}|ghp_[0-9A-Za-z]{36}|xox[bp]-[0-9A-Za-z-]+")
    achados = []
    for a in arquivos:
        caminho = RAIZ / a
        if caminho.suffix in {".png", ".jpg", ".docx", ".ico", ".svg", ".pyc"} or not caminho.is_file():
            continue
        if padroes.search(caminho.read_text(encoding="utf-8", errors="ignore")):
            achados.append(a)
    assert achados == [] or achados == ["backend/tests/test_seguranca_revisao.py"]


def test_producao_desliga_documentacao_interativa():
    env = {**os.environ, "APP_ENV": "production", "SECRET_KEY": "s" * 40, "DATABASE_PASSWORD": "senha-forte-de-teste",
           "ADMIN_SENHA": "Admin@Forte123", "DATABASE_USER": "ct_app"}
    codigo = "from app.main import app; print(app.docs_url, app.redoc_url, app.openapi_url)"
    saida = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ / "backend", env=env, capture_output=True, text=True)
    assert saida.returncode == 0, saida.stderr
    assert saida.stdout.split() == ["None", "None", "None"]


def test_desenvolvimento_mantem_documentacao(client):
    assert client.get("/api/openapi.json").status_code == 200


@pytest.mark.parametrize("cabecalho,valor", [("x-content-type-options", "nosniff"), ("x-frame-options", "DENY"),
                                             ("referrer-policy", "no-referrer"), ("cache-control", "no-store")])
def test_cabecalhos_de_seguranca_em_toda_resposta(client, cabecalho, valor):
    for rota in ("/api/health", "/api/auth/me", "/api/rota-inexistente"):
        assert client.get(rota).headers.get(cabecalho) == valor, rota
