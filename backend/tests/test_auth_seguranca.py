"""RF01 e RNF02 — Autenticação, perfis e autorização no backend."""

import pytest

from tests.conftest import SENHA, comprar


def _registro(email="nova@teste.com", cpf="12345678901", cnpj="11222333000181", perfil="VENDEDOR"):
    return {"nome": "Nova Pessoa", "cpf": cpf, "email": email, "senha": SENHA, "perfil": perfil,
            "empresa": {"razao_social": "[FICTÍCIO] Nova Ltda", "cnpj": cnpj}}


def test_autocadastro_cria_empresa_pendente(client):
    r = client.post("/api/auth/registrar", json=_registro())
    assert r.status_code == 201, r.text
    assert r.json()["empresa"]["status"] == "PENDENTE"
    login = client.post("/api/auth/login", json={"email": "nova@teste.com", "senha": SENHA})
    assert login.status_code == 200 and login.json()["usuario"]["perfil"] == "VENDEDOR"


@pytest.mark.parametrize("perfil", ["ADMINISTRADOR", "AUDITOR", "CERTIFICADORA"])
def test_autocadastro_nao_permite_perfis_privilegiados(client, perfil):
    assert client.post("/api/auth/registrar", json=_registro(perfil=perfil)).status_code == 403


def test_email_cpf_cnpj_duplicados(client):
    assert client.post("/api/auth/registrar", json=_registro()).status_code == 201
    assert client.post("/api/auth/registrar", json=_registro(cpf="99999999999", cnpj="99888777000166")).json()["codigo"] == "EMAIL_DUPLICADO"
    assert client.post("/api/auth/registrar", json=_registro(email="b@teste.com", cnpj="99888777000166")).json()["codigo"] == "CPF_DUPLICADO"
    assert client.post("/api/auth/registrar", json=_registro(email="c@teste.com", cpf="99999999999")).json()["codigo"] == "CNPJ_DUPLICADO"


def test_senha_fraca_e_cpf_invalido(client):
    assert client.post("/api/auth/registrar", json={**_registro(), "senha": "abc12345"}).status_code == 422
    assert client.post("/api/auth/registrar", json=_registro(cpf="123")).status_code == 422


def test_login_invalido_e_limite_de_tentativas(client, fabrica, sql):
    u = fabrica.usuario("COMPRADOR")
    for _ in range(5):
        r = client.post("/api/auth/login", json={"email": u["email"], "senha": "Errada@123"})
        assert r.status_code == 401 and r.json()["detail"] == "E-mail ou senha inválidos"
    assert client.post("/api/auth/login", json={"email": u["email"], "senha": SENHA}).status_code == 429
    with sql.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM log_auditoria WHERE acao = 'LOGIN_FALHA'")
        assert cur.fetchone()[0] == 5


def test_admin_inicial_criado(client):
    r = client.post("/api/auth/login", json={"email": "admin@carbontrace.com", "senha": "Admin@12345"})
    assert r.status_code == 200 and r.json()["usuario"]["perfil"] == "ADMINISTRADOR"


@pytest.mark.parametrize("metodo,rota", [
    ("get", "/api/projetos"), ("get", "/api/carteira"), ("get", "/api/transacoes"), ("get", "/api/ledger"),
    ("post", "/api/ledger/verificar"), ("get", "/api/usuarios"), ("get", "/api/dashboard"),
])
def test_rotas_exigem_autenticacao(client, metodo, rota):
    assert getattr(client, metodo)(rota).status_code == 401


def test_autorizacao_por_perfil(client, cenario):
    c, v, a, cert = cenario["comprador"], cenario["vendedor"], cenario["auditor"], cenario["certificadora"]
    t = comprar(client, cenario).json()
    # Só o auditor audita transações
    for u in (c, v, cert):
        assert client.post(f"/api/transacoes/{t['id_transacao']}/auditoria", headers=u["headers"],
                           json={"resultado": "APROVADA", "parecer": "ok ok"}).status_code == 403
    # Comprador não cadastra projeto; auditor não usa o ledger de outra forma que leitura
    assert client.post("/api/projetos", headers=c["headers"], json={"nome": "Projeto X"}).status_code == 403
    assert client.get("/api/usuarios", headers=a["headers"]).status_code == 403
    assert client.get("/api/ledger", headers=v["headers"]).status_code == 403


def test_certificadora_so_avalia_projetos_designados(client, cenario, fabrica):
    outra = fabrica.usuario("CERTIFICADORA")
    v = cenario["vendedor"]
    p = client.post("/api/projetos", headers=v["headers"], json={
        "nome": "Projeto Solar", "id_certificadora": cenario["certificadora"]["id_certificadora"],
        "metodologias": [fabrica.metodologia()]}).json()
    client.post(f"/api/projetos/{p['id_projeto']}/enviar", headers=v["headers"])
    r = client.post(f"/api/projetos/{p['id_projeto']}/certificacao", headers=outra["headers"], json={"aprovado": True})
    assert r.status_code == 403


def test_vendedor_nao_altera_projeto_de_outra_empresa(client, cenario, fabrica):
    outro = fabrica.usuario("VENDEDOR")
    r = client.post(f"/api/projetos/{cenario['projeto']['id_projeto']}/monitoramentos", headers=outro["headers"],
                    json={"periodo_inicio": "2025-01-01", "periodo_fim": "2025-02-01"})
    assert r.status_code == 403


def test_empresa_nao_ve_transacao_alheia(client, cenario, fabrica):
    t = comprar(client, cenario).json()
    outro = fabrica.usuario("COMPRADOR")
    assert client.get(f"/api/transacoes/{t['id_transacao']}", headers=outro["headers"]).status_code == 403
    assert client.get("/api/transacoes", headers=outro["headers"]).json() == []


def test_perfil_vem_do_banco_e_usuario_desativado_perde_acesso(client, fabrica, sql):
    u = fabrica.usuario("COMPRADOR")
    with sql.cursor() as cur:
        cur.execute("UPDATE usuario SET ativo = 0 WHERE id_usuario = %s", (u["id"],))
    assert client.get("/api/auth/me", headers=u["headers"]).status_code == 401


def test_cabecalhos_e_csv_sem_formulas(client, cenario, sql):
    with sql.cursor() as cur:
        cur.execute("UPDATE projeto SET nome = '=HYPERLINK(1)'")
    r = client.get("/api/relatorios/co2.csv", headers=cenario["comprador"]["headers"])
    assert "'=HYPERLINK" in r.text
    assert r.headers["X-Content-Type-Options"] == "nosniff"


def test_producao_exige_segredos():
    from pydantic import ValidationError

    from app.config.settings import Settings

    with pytest.raises(ValidationError):
        Settings(app_env="production", secret_key="curta", database_password="x", database_user="root")
