"""Acesso de avaliador (simpósio): qualquer e-mail e senha criam um Comprador na empresa compradora compartilhada."""

from app.config import get_settings
from tests.conftest import comprar


def entrar(client, email, senha="1234"):
    return client.post("/api/auth/avaliador", json={"email": email, "senha": senha})


def cabecalho(r):
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_config_informa_modo_ativo(client):
    assert client.get("/api/auth/avaliador").json() == {"ativo": True}


def test_primeiro_acesso_cria_comprador_na_empresa_compartilhada(client):
    a, b = entrar(client, "Ana@Teste.com"), entrar(client, "bruno@teste.com", "abcd")
    assert a.status_code == 200 and b.status_code == 200, (a.text, b.text)
    ua, ub = a.json()["usuario"], b.json()["usuario"]
    assert ua["perfil"] == ub["perfil"] == "COMPRADOR"
    assert ua["email"] == "ana@teste.com" and ua["id_usuario"] != ub["id_usuario"]
    assert ua["id_empresa"] == ub["id_empresa"] and ua["empresa"]["status"] == "ATIVA"
    assert ua["empresa"]["razao_social"] == get_settings().avaliador_razao_social
    assert client.get("/api/auth/me", headers=cabecalho(a)).json()["id_usuario"] == ua["id_usuario"]


def test_acesso_seguinte_confere_a_senha(client):
    primeiro = entrar(client, "carla@teste.com", "senha1")
    assert entrar(client, "carla@teste.com", "senha1").json()["usuario"]["id_usuario"] == primeiro.json()["usuario"]["id_usuario"]
    assert client.post("/api/auth/login", json={"email": "carla@teste.com", "senha": "senha1"}).status_code == 200
    r = entrar(client, "carla@teste.com", "errada")
    assert r.status_code == 401 and r.json()["codigo"] == "CREDENCIAIS_INVALIDAS"


def test_email_de_conta_existente_nao_vira_avaliador(client, cenario):
    r = entrar(client, cenario["auditor"]["email"], "qualquer")
    assert r.status_code == 401


def test_avaliadores_compram_no_mesmo_anuncio_e_auditor_aprova(client, cenario):
    a, b = entrar(client, "dani@teste.com"), entrar(client, "edu@teste.com")
    ta = comprar(client, cenario, "5", comprador={"headers": cabecalho(a)})
    tb = comprar(client, cenario, "5", comprador={"headers": cabecalho(b)})
    assert ta.status_code == 201 and tb.status_code == 201, (ta.text, tb.text)
    r = client.post(f"/api/transacoes/{ta.json()['id_transacao']}/auditoria", headers=cenario["auditor"]["headers"],
                    json={"resultado": "APROVADA", "parecer": "Compra do avaliador conferida"})
    assert r.status_code == 200 and r.json()["status"] == "CONCLUIDA"


def test_permissoes_continuam_as_do_comprador(client):
    h = cabecalho(entrar(client, "fabi@teste.com"))
    assert client.get("/api/usuarios", headers=h).status_code == 403
    assert client.post("/api/projetos", headers=h, json={"nome": "Projeto X"}).status_code == 403


def test_senha_curta_e_email_invalido(client):
    assert entrar(client, "gabi@teste.com", "123").status_code == 422
    assert entrar(client, "nao-e-email", "1234").status_code == 422


def test_limite_de_contas_novas_por_ip(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "avaliador_max_por_ip", 2)
    assert entrar(client, "h1@teste.com").status_code == 200
    assert entrar(client, "h2@teste.com").status_code == 200
    assert entrar(client, "h3@teste.com").status_code == 429
    assert entrar(client, "h1@teste.com").status_code == 200


def test_modo_desligado(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "login_avaliador", False)
    assert client.get("/api/auth/avaliador").json() == {"ativo": False}
    assert entrar(client, "ivo@teste.com").status_code == 404
