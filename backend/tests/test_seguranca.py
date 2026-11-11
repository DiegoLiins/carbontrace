import os
from datetime import datetime, timedelta, timezone

import jwt
import pytest

ROTAS_PROTEGIDAS = [
    ("get", "/api/auth/me"), ("get", "/api/projetos"), ("get", "/api/creditos"), ("get", "/api/transacoes"),
    ("get", "/api/dashboard"), ("get", "/api/relatorios/co2"), ("get", "/api/usuarios"), ("post", "/api/auditoria/hash"),
]


@pytest.mark.parametrize("metodo,rota", ROTAS_PROTEGIDAS)
def test_rotas_exigem_autenticacao(client, metodo, rota):
    assert getattr(client, metodo)(rota).status_code == 401


def _token(payload, segredo=os.environ["SECRET_KEY"], alg="HS256"):
    return jwt.encode(payload, segredo, algorithm=alg)


def test_token_adulterado_ou_expirado_rejeitado(client, criar_usuario):
    u = criar_usuario("COMPRADOR")
    agora = datetime.now(timezone.utc)
    invalidos = [
        u["token"][:-3] + "abc",
        _token({"sub": str(u["id"]), "perfil": "ADMIN", "exp": agora + timedelta(hours=1)}, segredo="outro-segredo"),
        _token({"sub": str(u["id"]), "perfil": "COMPRADOR", "exp": agora - timedelta(minutes=1)}),
        jwt.encode({"sub": str(u["id"]), "perfil": "ADMIN", "exp": agora + timedelta(hours=1)}, None, algorithm="none"),
        _token({"perfil": "ADMIN", "exp": agora + timedelta(hours=1)}),
    ]
    for token in invalidos:
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_perfil_vem_do_banco_e_nao_do_token(client, criar_usuario):
    """Mesmo com claim perfil=ADMIN válida, a autorização usa o perfil armazenado no banco."""
    u = criar_usuario("COMPRADOR")
    token = _token({"sub": str(u["id"]), "perfil": "ADMIN", "exp": datetime.now(timezone.utc) + timedelta(hours=1)})
    assert client.get("/api/usuarios", headers={"Authorization": f"Bearer {token}"}).status_code == 403


def test_usuario_desativado_perde_acesso(client, criar_usuario):
    admin = client.post("/api/auth/login", json={"email": "admin@carbontrace.com", "senha": "Admin@12345"}).json()
    u = criar_usuario("VENDEDOR")
    r = client.patch(f"/api/usuarios/{u['id']}", json={"ativo": False},
                     headers={"Authorization": f"Bearer {admin['access_token']}"})
    assert r.status_code == 200
    assert client.get("/api/auth/me", headers=u["headers"]).status_code == 401


def test_autorizacao_por_perfil(client, criar_usuario, cenario):
    comprador, vendedor, auditor = cenario["comprador"], cenario["vendedor"], cenario["auditor"]
    projeto = {"nome": "Projeto X", "tipo": "OUTRO", "localizacao": "SP"}
    assert client.post("/api/projetos", headers=comprador["headers"], json=projeto).status_code == 403
    assert client.post("/api/projetos", headers=auditor["headers"], json=projeto).status_code == 403
    assert client.get("/api/usuarios", headers=vendedor["headers"]).status_code == 403
    assert client.post("/api/auditoria/hash", headers=comprador["headers"]).status_code == 403
    assert client.post("/api/transacoes", headers=vendedor["headers"],
                       json={"credito_id": cenario["credito"]["id"]}).status_code == 403

    novo = client.post("/api/creditos", headers=vendedor["headers"],
                       json={"projeto_id": cenario["projeto"]["id"], "ano_referencia": 2024, "toneladas_co2": "5"}).json()
    for u in (vendedor, comprador):
        r = client.post(f"/api/creditos/{novo['id']}/validar", headers=u["headers"], json={"resultado": "APROVADO"})
        assert r.status_code == 403


def test_vendedor_nao_altera_projeto_de_outro(client, criar_usuario, cenario):
    outro = criar_usuario("VENDEDOR")
    pid = cenario["projeto"]["id"]
    assert client.patch(f"/api/projetos/{pid}", headers=outro["headers"], json={"nome": "Invadido"}).status_code == 403
    assert client.delete(f"/api/projetos/{pid}", headers=outro["headers"]).status_code == 403
    r = client.post("/api/creditos", headers=outro["headers"],
                    json={"projeto_id": pid, "ano_referencia": 2024, "toneladas_co2": "10"})
    assert r.status_code == 403
    cid = cenario["credito"]["id"]
    assert client.delete(f"/api/creditos/{cid}/oferta", headers=outro["headers"]).status_code == 403


def test_comprador_nao_ve_transacao_alheia(client, criar_usuario, cenario):
    t = client.post("/api/transacoes", headers=cenario["comprador"]["headers"],
                    json={"credito_id": cenario["credito"]["id"]}).json()
    intruso = criar_usuario("COMPRADOR")
    assert client.get(f"/api/transacoes/{t['id']}", headers=intruso["headers"]).status_code == 403
    assert client.get("/api/transacoes", headers=intruso["headers"]).json() == []


def test_tentativa_de_sql_injection_tratada_como_texto(client, cenario):
    h = cenario["vendedor"]["headers"]
    r = client.get("/api/projetos", headers=h, params={"busca": "' OR 1=1; DROP TABLE projetos; --"})
    assert r.status_code == 200 and r.json() == []
    r = client.post("/api/auth/login", json={"email": "admin@carbontrace.com' OR '1'='1", "senha": "x"})
    assert r.status_code in (401, 422)
    assert len(client.get("/api/projetos", headers=h).json()) == 1


def test_validacao_de_entrada(client, cenario):
    h = cenario["vendedor"]["headers"]
    pid = cenario["projeto"]["id"]
    for corpo in ({"projeto_id": pid, "ano_referencia": 2025, "toneladas_co2": "-10"},
                  {"projeto_id": pid, "ano_referencia": 1500, "toneladas_co2": "10"},
                  {"projeto_id": pid, "ano_referencia": 2025, "toneladas_co2": "abc"}):
        assert client.post("/api/creditos", headers=h, json=corpo).status_code == 422


def test_cabecalhos_de_seguranca(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["banco"] == "ok"
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"


def test_cors_restrito_a_origens_configuradas(client):
    permitida = client.options("/api/projetos", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    negada = client.options("/api/projetos", headers={"Origin": "http://malicioso.com", "Access-Control-Request-Method": "GET"})
    assert permitida.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in negada.headers


def test_csv_neutraliza_formulas(client, criar_usuario):
    v = criar_usuario("VENDEDOR")
    a = criar_usuario("AUDITOR")
    p = client.post("/api/projetos", headers=v["headers"], json={"nome": "=HYPERLINK(\"x\")", "tipo": "OUTRO", "localizacao": "SP"}).json()
    c = client.post("/api/creditos", headers=v["headers"], json={"projeto_id": p["id"], "ano_referencia": 2025, "toneladas_co2": "1"}).json()
    client.post(f"/api/creditos/{c['id']}/validar", headers=a["headers"], json={"resultado": "APROVADO"})
    texto = client.get("/api/relatorios/co2.csv", headers=v["headers"]).text
    assert "'=HYPERLINK" in texto
