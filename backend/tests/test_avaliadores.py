"""Acesso de avaliador (simpósio): login nome.sobrenome (domínio fixo) e senha criam um Comprador na empresa compartilhada."""

from app.config import get_settings
from tests.conftest import comprar

DOMINIO = "carbontrace.com.br"


def entrar(client, login, senha="1234"):
    return client.post("/api/auth/avaliador", json={"login": login, "senha": senha})


def cabecalho(r):
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_config_informa_modo_ativo_e_dominio(client):
    assert client.get("/api/auth/avaliador").json() == {"ativo": True, "dominio": DOMINIO}


def test_primeiro_acesso_cria_comprador_na_empresa_compartilhada(client):
    a, b = entrar(client, "Ana Silva"), entrar(client, "bruno.costa", "abcd")
    assert a.status_code == 200 and b.status_code == 200, (a.text, b.text)
    ua, ub = a.json()["usuario"], b.json()["usuario"]
    assert ua["perfil"] == ub["perfil"] == "COMPRADOR"
    assert ua["email"] == f"ana.silva@{DOMINIO}" and ua["nome"] == "Ana Silva" and ua["id_usuario"] != ub["id_usuario"]
    assert ua["id_empresa"] == ub["id_empresa"] and ua["empresa"]["status"] == "ATIVA"
    assert ua["empresa"]["razao_social"] == get_settings().avaliador_razao_social
    assert client.get("/api/auth/me", headers=cabecalho(a)).json()["id_usuario"] == ua["id_usuario"]


def test_login_normalizado_nao_repete_conta(client):
    primeiro = entrar(client, "joao.pereira").json()["usuario"]["id_usuario"]
    for variacao in ("João Pereira", " JOAO  PEREIRA ", "joao_pereira", "joão-pereira"):
        r = entrar(client, variacao)
        assert r.status_code == 200 and r.json()["usuario"]["id_usuario"] == primeiro, (variacao, r.text)
    outro = entrar(client, "joao.pereira2", "5678")
    assert outro.status_code == 200 and outro.json()["usuario"]["id_usuario"] != primeiro
    assert outro.json()["usuario"]["nome"] == "Joao Pereira"


def test_acesso_seguinte_confere_a_senha_e_login_em_uso(client):
    primeiro = entrar(client, "carla.dias", "senha1")
    assert entrar(client, "carla.dias", "senha1").json()["usuario"]["id_usuario"] == primeiro.json()["usuario"]["id_usuario"]
    assert client.post("/api/auth/login", json={"email": f"carla.dias@{DOMINIO}", "senha": "senha1"}).status_code == 200
    r = entrar(client, "carla.dias", "outra")
    assert r.status_code == 409 and r.json()["codigo"] == "LOGIN_EM_USO" and "carla.dias" in r.json()["detail"]


def test_login_precisa_de_nome_e_sobrenome(client):
    for invalido in ("ana", "ana.", "ana@teste.com", "ana.silva@x.com", "12.34", "ana..silva!"):
        r = entrar(client, invalido)
        assert r.status_code == 400 and r.json()["codigo"] == "LOGIN_INVALIDO", (invalido, r.text)


def test_avaliadores_compram_no_mesmo_anuncio_e_auditor_aprova(client, cenario):
    a, b = entrar(client, "dani.souza"), entrar(client, "edu.alves")
    ta = comprar(client, cenario, "5", comprador={"headers": cabecalho(a)})
    tb = comprar(client, cenario, "5", comprador={"headers": cabecalho(b)})
    assert ta.status_code == 201 and tb.status_code == 201, (ta.text, tb.text)
    r = client.post(f"/api/transacoes/{ta.json()['id_transacao']}/auditoria", headers=cenario["auditor"]["headers"],
                    json={"resultado": "APROVADA", "parecer": "Compra do avaliador conferida"})
    assert r.status_code == 200 and r.json()["status"] == "CONCLUIDA"


def test_permissoes_continuam_as_do_comprador(client):
    h = cabecalho(entrar(client, "fabi.rocha"))
    assert client.get("/api/usuarios", headers=h).status_code == 403
    assert client.post("/api/projetos", headers=h, json={"nome": "Projeto X"}).status_code == 403


def test_senha_curta_e_login_curto(client):
    assert entrar(client, "gabi.lopes", "123").status_code == 422
    assert entrar(client, "ab", "1234").status_code == 422


def test_limite_de_contas_novas_por_ip(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "avaliador_max_por_ip", 2)
    assert entrar(client, "hugo.um").status_code == 200
    assert entrar(client, "hugo.dois").status_code == 200
    assert entrar(client, "hugo.tres").status_code == 429
    assert entrar(client, "hugo.um").status_code == 200


def test_modo_desligado(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "login_avaliador", False)
    assert client.get("/api/auth/avaliador").json()["ativo"] is False
    assert entrar(client, "ivo.lima").status_code == 404
