from datetime import datetime, timedelta, timezone

import jwt

from tests.conftest import SENHA


def test_registro_e_login(client):
    r = client.post("/api/auth/registrar", json={"nome": "Ana", "email": "Ana@Teste.com", "senha": SENHA, "perfil": "VENDEDOR"})
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["email"] == "ana@teste.com" and corpo["perfil"] == "VENDEDOR"
    assert "senha" not in corpo and "senha_hash" not in corpo

    r = client.post("/api/auth/login", json={"email": "ana@teste.com", "senha": SENHA})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["email"] == "ana@teste.com"


def test_autocadastro_nao_permite_perfis_privilegiados(client):
    for perfil in ("ADMIN", "AUDITOR"):
        r = client.post("/api/auth/registrar", json={"nome": "Xavier", "email": f"{perfil}@t.com", "senha": SENHA, "perfil": perfil})
        assert r.status_code == 403


def test_email_duplicado(client):
    dados = {"nome": "Ana", "email": "ana@t.com", "senha": SENHA, "perfil": "COMPRADOR"}
    assert client.post("/api/auth/registrar", json=dados).status_code == 201
    assert client.post("/api/auth/registrar", json=dados).status_code == 409


def test_senha_fraca_rejeitada(client):
    r = client.post("/api/auth/registrar", json={"nome": "Ana", "email": "a@t.com", "senha": "12345678", "perfil": "COMPRADOR"})
    assert r.status_code == 422


def test_login_invalido_mensagem_generica(client, criar_usuario):
    u = criar_usuario("COMPRADOR")
    errada = client.post("/api/auth/login", json={"email": u["email"], "senha": "Errada@123"})
    inexistente = client.post("/api/auth/login", json={"email": "nao@existe.com", "senha": "Errada@123"})
    assert errada.status_code == inexistente.status_code == 401
    assert errada.json() == inexistente.json()


def test_limite_de_tentativas_de_login(client, criar_usuario):
    u = criar_usuario("COMPRADOR")
    for _ in range(5):
        assert client.post("/api/auth/login", json={"email": u["email"], "senha": "Errada@123"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": u["email"], "senha": SENHA}).status_code == 429


def test_admin_inicial_criado(client):
    r = client.post("/api/auth/login", json={"email": "admin@carbontrace.com", "senha": "Admin@12345"})
    assert r.status_code == 200 and r.json()["usuario"]["perfil"] == "ADMIN"
