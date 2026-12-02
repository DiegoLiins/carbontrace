"""Acesso de visitante (simpósio): escolha do perfil sem senha, conta própria por visitante e proteções."""

import pytest

from app.config import get_settings
from tests.conftest import comprar


def entrar(client, perfil):
    r = client.post("/api/auth/visitante", json={"perfil": perfil})
    assert r.status_code == 200, r.text
    corpo = r.json()
    return {**corpo["usuario"], "headers": {"Authorization": f"Bearer {corpo['access_token']}"}}


def test_config_informa_modo_ativo(client):
    assert client.get("/api/auth/visitante").json() == {"ativo": True}


@pytest.mark.parametrize("perfil", ["ADMINISTRADOR", "VENDEDOR", "COMPRADOR", "AUDITOR", "CERTIFICADORA"])
def test_cada_perfil_entra_sem_senha(client, fabrica, perfil):
    fabrica.certificadora()
    v = entrar(client, perfil)
    assert v["perfil"] == perfil and v["email"].endswith("@visitante.carbontrace.app")
    me = client.get("/api/auth/me", headers=v["headers"])
    assert me.status_code == 200 and me.json()["id_usuario"] == v["id_usuario"]
    if perfil in ("VENDEDOR", "COMPRADOR"):
        assert v["empresa"]["status"] == "ATIVA"
    if perfil == "CERTIFICADORA":
        assert v["id_certificadora"] is not None


def test_cada_clique_cria_conta_e_empresa_proprias(client):
    a, b = entrar(client, "COMPRADOR"), entrar(client, "COMPRADOR")
    assert a["id_usuario"] != b["id_usuario"] and a["id_empresa"] != b["id_empresa"]


def test_visitante_comprador_compra_e_visitante_auditor_aprova(client, cenario):
    comprador, auditor = entrar(client, "COMPRADOR"), entrar(client, "AUDITOR")
    t = comprar(client, cenario, "5", comprador=comprador)
    assert t.status_code == 201, t.text
    assert comprar(client, cenario, "6", comprador=comprador).status_code == 201
    r = client.post(f"/api/transacoes/{t.json()['id_transacao']}/auditoria", headers=auditor["headers"],
                    json={"resultado": "APROVADA", "parecer": "Conferido pelo visitante"})
    assert r.status_code == 200 and r.json()["status"] == "CONCLUIDA"


def test_permissoes_do_perfil_continuam_valendo(client):
    comprador = entrar(client, "COMPRADOR")
    assert client.get("/api/usuarios", headers=comprador["headers"]).status_code == 403
    assert client.post("/api/projetos", headers=comprador["headers"], json={"nome": "Projeto X"}).status_code == 403


def test_visitante_admin_nao_altera_contas_base(client, fabrica):
    admin = entrar(client, "ADMINISTRADOR")
    base = fabrica.usuario("COMPRADOR")
    r = client.patch(f"/api/usuarios/{base['id']}", headers=admin["headers"], json={"ativo": False})
    assert r.status_code == 403 and r.json()["codigo"] == "VISITANTE_PROTEGIDO"
    r = client.patch(f"/api/empresas/{base['id_empresa']}", headers=admin["headers"], json={"status": "INATIVA"})
    assert r.status_code == 403
    cert = fabrica.certificadora()
    assert client.patch(f"/api/certificadoras/{cert}", headers=admin["headers"], json={"status": "INATIVA"}).status_code == 403
    outro = entrar(client, "COMPRADOR")
    r = client.patch(f"/api/usuarios/{outro['id_usuario']}", headers=admin["headers"], json={"ativo": False})
    assert r.status_code == 200
    r = client.patch(f"/api/empresas/{outro['id_empresa']}", headers=admin["headers"], json={"status": "INATIVA"})
    assert r.status_code == 200


def test_visitante_admin_aprova_empresa_pendente(client, fabrica):
    admin = entrar(client, "ADMINISTRADOR")
    pendente = fabrica.empresa("PENDENTE")
    r = client.patch(f"/api/empresas/{pendente}", headers=admin["headers"], json={"status": "ATIVA"})
    assert r.status_code == 200 and r.json()["status"] == "ATIVA"


def test_limite_por_ip(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "visitante_max_por_ip", 2)
    entrar(client, "AUDITOR")
    entrar(client, "AUDITOR")
    assert client.post("/api/auth/visitante", json={"perfil": "AUDITOR"}).status_code == 429


def test_modo_desligado(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "login_visitante", False)
    assert client.get("/api/auth/visitante").json() == {"ativo": False}
    assert client.post("/api/auth/visitante", json={"perfil": "COMPRADOR"}).status_code == 404


def test_perfil_invalido(client):
    assert client.post("/api/auth/visitante", json={"perfil": "ROOT"}).status_code == 422
