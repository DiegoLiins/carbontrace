"""Regressões apontadas na revisão do PR #1."""

import pytest
from pydantic import ValidationError

from app.config import Settings


def test_dashboard_nao_expoe_transacoes_alheias(client, criar_usuario, cenario):
    r = client.post("/api/transacoes", headers=cenario["comprador"]["headers"], json={"credito_id": cenario["credito"]["id"]})
    assert r.status_code == 201
    outro = criar_usuario("COMPRADOR")
    assert client.get("/api/dashboard", headers=outro["headers"]).json()["ultimas_transacoes"] == []
    assert len(client.get("/api/dashboard", headers=cenario["comprador"]["headers"]).json()["ultimas_transacoes"]) == 1
    assert len(client.get("/api/dashboard", headers=cenario["auditor"]["headers"]).json()["ultimas_transacoes"]) == 1


def test_compra_rejeita_preco_diferente_do_confirmado(client, cenario):
    cid, v, c = cenario["credito"]["id"], cenario["vendedor"], cenario["comprador"]
    client.post(f"/api/creditos/{cid}/oferta", headers=v["headers"], json={"preco_tonelada": "80.00"})
    r = client.post("/api/transacoes", headers=c["headers"], json={"credito_id": cid, "preco_tonelada": "50.00"})
    assert r.status_code == 409
    r = client.post("/api/transacoes", headers=c["headers"], json={"credito_id": cid, "preco_tonelada": "80.00"})
    assert r.status_code == 201 and r.json()["preco_tonelada"] == "80.00"


def test_atualizacao_com_nulo_retorna_422(client, cenario):
    pid = cenario["projeto"]["id"]
    r = client.patch(f"/api/projetos/{pid}", headers=cenario["vendedor"]["headers"], json={"nome": None})
    assert r.status_code == 422


def test_email_longo_retorna_422(client):
    email = "a" * 60 + "@" + ".".join(["b" * 60] * 2) + ".com"
    r = client.post("/api/auth/registrar", json={"nome": "Fulano", "email": email, "senha": "Senha@123", "perfil": "COMPRADOR"})
    assert r.status_code == 422


def test_senha_acima_de_72_bytes_rejeitada(client):
    senha = "é" * 40 + "Ab1"  # 43 caracteres, 83 bytes
    r = client.post("/api/auth/registrar", json={"nome": "Fulano", "email": "f@teste.com", "senha": senha, "perfil": "COMPRADOR"})
    assert r.status_code == 422


def test_producao_exige_segredos():
    with pytest.raises(ValidationError):
        Settings(app_env="production", secret_key="troque-este-segredo-em-producao", admin_senha="Outra@Senha1")
    with pytest.raises(ValidationError):
        Settings(app_env="production", secret_key="x" * 40, admin_senha="Admin@12345", database_password="Senha@Banco1")
    with pytest.raises(ValidationError):
        Settings(app_env="development", database_user="root")
    with pytest.raises(ValidationError):
        Settings(app_env="production", secret_key="x" * 40, admin_senha="Outra@Senha1", database_password="carbontrace")
    assert Settings(app_env="production", secret_key="x" * 40, admin_senha="Outra@Senha1", database_password="Senha@Banco1")


def test_falha_do_banco_nao_consome_tentativas_de_login(client, criar_usuario, monkeypatch):
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.orm import Session

    u = criar_usuario("COMPRADOR")
    original = Session.execute

    def falhar(self, *a, **k):
        raise OperationalError("SELECT", {}, Exception("banco indisponível"))

    monkeypatch.setattr(Session, "execute", falhar)
    for _ in range(6):
        assert client.post("/api/auth/login", json={"email": u["email"], "senha": "Senha@123"}).status_code >= 500
    monkeypatch.setattr(Session, "execute", original)
    assert client.post("/api/auth/login", json={"email": u["email"], "senha": "Senha@123"}).status_code == 200
