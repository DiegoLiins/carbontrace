"""Prompt 06 — Matriz de acesso por perfil, logout e tentativas de escalonamento de privilégio."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.config import get_settings
from tests.conftest import SENHA, comprar

TODOS = {"ADMINISTRADOR", "VENDEDOR", "COMPRADOR", "AUDITOR", "CERTIFICADORA"}
ADM, VEN, COM, AUD, CER = "ADMINISTRADOR", "VENDEDOR", "COMPRADOR", "AUDITOR", "CERTIFICADORA"

# (método, rota, corpo, perfis com acesso). Os ids entre chaves vêm do cenário. Além do perfil, o backend
# confere a posse: só a empresa dona do crédito anuncia, e só quem pediu (ou o administrador) cancela a compra.
MATRIZ = [
    ("GET", "/api/auth/me", None, TODOS),
    ("GET", "/api/dashboard", None, TODOS),
    ("GET", "/api/relatorios/co2", None, TODOS),
    ("GET", "/api/projetos", None, TODOS),
    ("GET", "/api/projetos/{pid}", None, TODOS),
    ("GET", "/api/projetos/{pid}/historico", None, TODOS),
    ("GET", "/api/projetos/{pid}/responsaveis", None, {ADM, VEN}),
    ("GET", "/api/creditos", None, TODOS),
    ("GET", "/api/ofertas", None, TODOS),
    ("GET", "/api/certificadoras", None, TODOS),
    ("GET", "/api/metodologias", None, TODOS),
    ("GET", "/api/empresas/ativas", None, TODOS),
    ("GET", "/api/usuarios", None, {ADM}),
    ("POST", "/api/usuarios", {"nome": "Novo Auditor", "cpf": "98765432100", "email": "novo.auditor@teste.com",
                               "senha": SENHA, "perfil": "AUDITOR"}, {ADM}),
    ("PATCH", "/api/usuarios/{uid_comprador}", {"ativo": False}, {ADM}),
    ("GET", "/api/empresas", None, {ADM, AUD}),
    ("POST", "/api/empresas", {"razao_social": "[FICTÍCIO] Nova", "cnpj": "55666777000199"}, {ADM}),
    ("PATCH", "/api/empresas/{eid_vendedor}", {"nome_fantasia": "Verde"}, {ADM, VEN}),
    ("POST", "/api/certificadoras", {"nome": "[FICTÍCIO] Cert Nova", "cnpj": "44555666000177"}, {ADM}),
    ("POST", "/api/metodologias", {"nome": "VM9999", "versao": "1.0"}, {ADM}),
    ("GET", "/api/creditos/{cid}/resumo", None, TODOS),
    ("GET", "/api/creditos/{cid}/movimentacoes", None, TODOS),
    ("GET", "/api/creditos/{cid}/carteiras", None, {ADM, AUD}),
    ("POST", "/api/creditos/{cid}/cancelar", None, {ADM}),
    ("GET", "/api/empresas/{eid_vendedor}/carteira", None, {ADM, AUD}),
    ("GET", "/api/carteira", None, {VEN, COM}),
    ("GET", "/api/ofertas/minhas", None, {VEN, COM}),
    ("POST", "/api/ofertas", {"id_credito": "{cid}", "quantidade": "10", "preco_tco2e": "40.00"}, {VEN}),
    ("POST", "/api/ofertas/{oid}/cancelar", None, {ADM, VEN}),
    ("POST", "/api/projetos", {"nome": "Projeto Novo"}, {VEN}),
    ("PATCH", "/api/projetos/{pid}", {"descricao": "Atualizado"}, {ADM, VEN}),
    ("POST", "/api/projetos/{pid}/certificacao", {"aprovado": True, "parecer": "ok", "quantidade_creditos": "1"}, {CER}),
    ("POST", "/api/projetos/{pid}/situacao", {"status": "SUSPENSO"}, {ADM}),
    ("POST", "/api/projetos/{pid}/monitoramentos", {"periodo_inicio": "2025-01-01", "periodo_fim": "2025-06-30"}, {ADM, VEN}),
    ("GET", "/api/monitoramentos/para-certificar", None, {CER}),
    ("GET", "/api/ledger", None, {ADM, AUD}),
    ("POST", "/api/ledger/verificar", None, {ADM, AUD}),
    ("GET", "/api/ledger/auditorias", None, {ADM, AUD}),
    ("GET", "/api/monitoramento", None, {ADM}),
    ("GET", "/api/logs", None, {ADM, AUD}),
    ("POST", "/api/transacoes/compras", {"id_oferta": "{oid}", "quantidade": "1", "preco_esperado": "50.00"}, {COM, VEN}),
    ("POST", "/api/transacoes/{tid}/cancelar", None, {ADM, COM}),
    ("POST", "/api/transacoes/{tid}/auditoria", {"resultado": "APROVADA", "parecer": "Conferido"}, {AUD}),
    ("GET", "/api/health/banco", None, {ADM}),
    ("GET", "/api/validacoes/pendentes", None, {ADM, AUD}),
    ("GET", "/api/validacoes", None, {ADM, AUD}),
    ("POST", "/api/creditos/{cid}/validacao", {"aprovado": True, "justificativa": "Conferido em campo"}, {AUD}),
]


@pytest.fixture
def perfis(client, cenario):
    r = client.post("/api/auth/login", json={"email": "admin@carbontrace.com", "senha": "Admin@12345"})
    assert r.status_code == 200, r.text
    t = comprar(client, cenario, "1").json()
    ids = {"pid": cenario["projeto"]["id_projeto"], "cid": cenario["credito"]["id_credito"],
           "oid": cenario["oferta"]["id_oferta"], "tid": t["id_transacao"],
           "eid_vendedor": cenario["vendedor"]["id_empresa"], "uid_comprador": cenario["comprador"]["id"]}
    headers = {ADM: {"Authorization": f"Bearer {r.json()['access_token']}"}, VEN: cenario["vendedor"]["headers"],
               COM: cenario["comprador"]["headers"], AUD: cenario["auditor"]["headers"],
               CER: cenario["certificadora"]["headers"]}
    return headers, ids


def _preencher(valor, ids):
    if isinstance(valor, str):
        return int(ids[valor[1:-1]]) if valor.startswith("{") and valor.endswith("}") else valor.format(**ids)
    if isinstance(valor, dict):
        return {k: _preencher(v, ids) for k, v in valor.items()}
    return valor


@pytest.mark.parametrize("metodo,rota,corpo,permitidos", MATRIZ, ids=[f"{m} {r}" for m, r, _, _ in MATRIZ])
def test_matriz_de_acesso(client, perfis, metodo, rota, corpo, permitidos):
    headers, ids = perfis
    url = rota.format(**ids)
    corpo = _preencher(corpo, ids)
    # Os negados vêm primeiro: uma chamada permitida pode mudar o estado do registro.
    for perfil in sorted(TODOS - permitidos):
        r = client.request(metodo, url, headers=headers[perfil], json=corpo)
        assert r.status_code == 403, f"{perfil} deveria ser negado: {r.status_code} {r.text}"
    for perfil in sorted(permitidos):
        r = client.request(metodo, url, headers=headers[perfil], json=corpo)
        assert r.status_code not in (401, 403) and r.status_code < 500, f"{perfil}: {r.status_code} {r.text}"
    assert client.request(metodo, url, json=corpo).status_code == 401


def _consultar(sql, comando, *args):
    with sql.cursor() as cur:
        cur.execute(comando, args)
        return cur.fetchall()


def _login(client, email):
    r = client.post("/api/auth/login", json={"email": email, "senha": SENHA})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_logout_revoga_tokens_anteriores(client, fabrica):
    v = fabrica.usuario("VENDEDOR")
    outro_aparelho = _login(client, v["email"])
    assert client.post("/api/auth/logout", headers=v["headers"]).status_code == 204
    for h in (v["headers"], outro_aparelho):
        r = client.get("/api/auth/me", headers=h)
        assert r.status_code == 401 and r.json()["codigo"] == "SESSAO_ENCERRADA"
    assert client.post("/api/auth/logout", headers=v["headers"]).status_code == 401
    assert client.get("/api/auth/me", headers=_login(client, v["email"])).status_code == 200
    assert client.post("/api/auth/logout").status_code == 401


def test_logout_nao_afeta_outros_usuarios(client, fabrica, sql):
    v, c = fabrica.usuario("VENDEDOR"), fabrica.usuario("COMPRADOR")
    assert client.post("/api/auth/logout", headers=v["headers"]).status_code == 204
    assert client.get("/api/auth/me", headers=c["headers"]).status_code == 200
    assert _consultar(sql, "SELECT COUNT(*) FROM log_auditoria WHERE acao = 'LOGOUT' AND id_usuario = %s", v["id"])[0][0] == 1


def _token(payload, chave=None, alg="HS256"):
    s = get_settings()
    agora = datetime.now(timezone.utc)
    base = {"iat": agora, "exp": agora + timedelta(minutes=5)}
    return {"Authorization": f"Bearer {jwt.encode({**base, **payload}, chave or s.secret_key, algorithm=alg)}"}


def test_token_adulterado_ou_incompleto(client, fabrica):
    v = fabrica.usuario("VENDEDOR")
    sub = str(v["id"])
    assert client.get("/api/auth/me", headers=_token({"sub": sub, "sid": 10**9}, chave="x" * 40)).status_code == 401
    assert client.get("/api/auth/me", headers=_token({"sub": sub})).status_code == 401
    assert client.get("/api/auth/me", headers=_token({"sub": sub, "sid": "abc"})).status_code == 401
    nenhum = jwt.encode({"sub": sub, "sid": 10**9, "exp": 9999999999}, None, algorithm="none")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {nenhum}"}).status_code == 401


def test_perfil_do_token_e_ignorado(client, fabrica):
    v = fabrica.usuario("VENDEDOR")
    h = _token({"sub": str(v["id"]), "sid": 10**9, "perfil": "ADMINISTRADOR"})
    assert client.get("/api/auth/me", headers=h).json()["perfil"] == "VENDEDOR"
    assert client.get("/api/usuarios", headers=h).status_code == 403


def test_usuario_comum_nao_se_promove(client, fabrica, sql):
    v = fabrica.usuario("VENDEDOR")
    assert client.patch(f"/api/usuarios/{v['id']}", headers=v["headers"],
                        json={"perfil": "ADMINISTRADOR"}).status_code == 403
    assert client.patch(f"/api/empresas/{v['id_empresa']}", headers=v["headers"],
                        json={"status": "ATIVA"}).status_code == 403
    r = client.post("/api/auth/registrar", json={
        "nome": "Pessoa Esperta", "cpf": "12345678909", "email": "esperta@teste.com", "senha": SENHA,
        "perfil": "COMPRADOR", "id_perfil": 1, "id_certificadora": 1,
        "empresa": {"razao_social": "[FICTÍCIO] Esperta", "cnpj": "11222333000181", "status": "ATIVA"}})
    assert r.status_code == 201, r.text
    assert r.json()["perfil"] == "COMPRADOR"
    linha = _consultar(sql, "SELECT p.nome, u.id_certificadora, e.status FROM usuario u JOIN perfil p USING (id_perfil) "
                "JOIN empresa e USING (id_empresa) WHERE u.email = 'esperta@teste.com'")[0]
    assert linha == ("COMPRADOR", None, "PENDENTE")
