"""Prompt 08 — Validação de créditos pelo Auditor: permissões, aprovação, reprovação e rastreabilidade."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pymysql
import pytest

from tests.conftest import TEST_DB, conectar, executar, projeto_aprovado

JUST = "Evidências e medições conferidas em campo"


@pytest.fixture
def base(client, fabrica):
    v, cert, aud = fabrica.usuario("VENDEDOR"), fabrica.usuario("CERTIFICADORA"), fabrica.usuario("AUDITOR")
    projeto, credito = projeto_aprovado(client, v, cert, fabrica.metodologia())
    return {"v": v, "cert": cert, "aud": aud, "projeto": projeto, "credito": credito, "cid": credito["id_credito"]}


def _validar(client, base, aprovado=True, quem=None, justificativa=JUST):
    return client.post(f"/api/creditos/{base['cid']}/validacao", headers=(quem or base["aud"])["headers"],
                       json={"aprovado": aprovado, "justificativa": justificativa})


def _carteira(client, usuario, cid):
    return next(c for c in client.get("/api/carteira", headers=usuario["headers"]).json() if c["credito"]["id_credito"] == cid)


def _admin(client):
    r = client.post("/api/auth/login", json={"email": "admin@carbontrace.com", "senha": "Admin@12345"})
    return {"headers": {"Authorization": f"Bearer {r.json()['access_token']}"}}


def test_credito_nasce_bloqueado_e_entra_na_fila(client, base):
    assert base["credito"]["validacao"] == "PENDENTE"
    cart = _carteira(client, base["v"], base["cid"])
    assert Decimal(cart["quantidade_disponivel"]) == 0 and Decimal(cart["quantidade_bloqueada"]) == Decimal("100")
    fila = client.get("/api/validacoes/pendentes", headers=base["aud"]["headers"])
    assert fila.status_code == 200 and [c["id_credito"] for c in fila.json()] == [base["cid"]]


def test_credito_de_monitoramento_tambem_aguarda_validacao(client, base):
    v, pid = base["v"], base["projeto"]["id_projeto"]
    m = client.post(f"/api/projetos/{pid}/monitoramentos", headers=v["headers"],
                    json={"periodo_inicio": "2025-01-01", "periodo_fim": "2025-06-30"}).json()
    client.post(f"/api/monitoramentos/{m['id_monitoramento']}/registros", headers=v["headers"],
                json={"tipo": "REMOCAO", "quantidade_tco2e": "20", "data_registro": "2025-03-01"})
    client.post(f"/api/monitoramentos/{m['id_monitoramento']}/concluir", headers=v["headers"])
    r = client.post(f"/api/monitoramentos/{m['id_monitoramento']}/decisao", headers=base["cert"]["headers"],
                    json={"aprovado": True})
    novo = r.json()["credito"]["id_credito"]
    fila = client.get("/api/validacoes/pendentes", headers=base["aud"]["headers"]).json()
    assert novo in [c["id_credito"] for c in fila]


def test_credito_pendente_nao_e_comercializado(client, base, fabrica):
    o = client.post("/api/ofertas", headers=base["v"]["headers"],
                    json={"id_credito": base["cid"], "quantidade": "10", "preco_tco2e": "40.00"})
    assert o.status_code == 400 and o.json()["codigo"] == "CREDITO_NAO_VALIDADO"
    t = client.post("/api/transacoes/transferencias", headers=base["v"]["headers"],
                    json={"id_credito": base["cid"], "id_empresa_destino": fabrica.empresa(), "quantidade": "5"})
    assert t.status_code == 400 and t.json()["codigo"] == "CREDITO_NAO_VALIDADO"


def test_aprovacao_libera_saldo_e_fica_registrada(client, base):
    r = _validar(client, base)
    assert r.status_code == 200, r.text
    assert r.json()["validacao"] == "APROVADO" and r.json()["status"] == "DISPONIVEL"
    cart = _carteira(client, base["v"], base["cid"])
    assert Decimal(cart["quantidade_disponivel"]) == Decimal("100") and Decimal(cart["quantidade_bloqueada"]) == 0
    assert client.get("/api/validacoes/pendentes", headers=base["aud"]["headers"]).json() == []
    o = client.post("/api/ofertas", headers=base["v"]["headers"],
                    json={"id_credito": base["cid"], "quantidade": "10", "preco_tco2e": "40.00"})
    assert o.status_code == 201, o.text

    hist = client.get("/api/validacoes", headers=base["aud"]["headers"]).json()
    assert len(hist) == 1
    ev = hist[0]
    assert ev["acao"] == "APROVAR_CREDITO" and ev["id_registro_afetado"] == str(base["cid"])
    assert ev["usuario"]["id_usuario"] == base["aud"]["id"] and ev["usuario"]["perfil"] == "AUDITOR"
    assert ev["detalhes"]["justificativa"] == JUST and ev["detalhes"]["decisao"] == "APROVADO"
    assert Decimal(ev["detalhes"]["quantidade_tco2e"]) == Decimal("100")
    assert ev["detalhes"]["codigo_rastreabilidade"] == base["credito"]["codigo_rastreabilidade"]


def test_reprovacao_cancela_o_credito(client, base):
    r = _validar(client, base, aprovado=False, justificativa="Evidência de plantio não corresponde à área")
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "CANCELADO" and r.json()["validacao"] == "REPROVADO"
    cart = _carteira(client, base["v"], base["cid"])
    assert Decimal(cart["quantidade_disponivel"]) == 0 and Decimal(cart["quantidade_bloqueada"]) == 0
    o = client.post("/api/ofertas", headers=base["v"]["headers"],
                    json={"id_credito": base["cid"], "quantidade": "1", "preco_tco2e": "40.00"})
    assert o.status_code == 400
    rep = client.get("/api/validacoes?decisao=REPROVADO", headers=base["aud"]["headers"]).json()
    assert [e["acao"] for e in rep] == ["REPROVAR_CREDITO"]
    assert client.get("/api/validacoes?decisao=APROVADO", headers=base["aud"]["headers"]).json() == []


@pytest.mark.parametrize("perfil", ["VENDEDOR", "COMPRADOR", "CERTIFICADORA", "ADMINISTRADOR"])
def test_somente_auditor_valida(client, base, fabrica, perfil):
    quem = {"VENDEDOR": base["v"], "CERTIFICADORA": base["cert"]}.get(perfil) or \
        (_admin(client) if perfil == "ADMINISTRADOR" else fabrica.usuario(perfil))
    assert _validar(client, base, quem=quem).status_code == 403
    assert client.get(f"/api/creditos/{base['cid']}", headers=base["v"]["headers"]).json()["validacao"] == "PENDENTE"


def test_vendedor_nao_aprova_o_proprio_credito(client, base):
    r = _validar(client, base, quem=base["v"])
    assert r.status_code == 403
    assert client.get("/api/validacoes/pendentes", headers=base["v"]["headers"]).status_code == 403


def test_auditor_da_mesma_empresa_nao_valida(client, base, fabrica):
    aud = fabrica.usuario("AUDITOR", id_empresa=base["v"]["id_empresa"])
    r = _validar(client, base, quem=aud)
    assert r.status_code == 403 and r.json()["codigo"] == "CONFLITO_DE_INTERESSE"


def test_auditor_inativo_nao_valida(client, base):
    executar("UPDATE usuario SET ativo = 0 WHERE id_usuario = %s", base["aud"]["id"])
    assert _validar(client, base).status_code in (401, 403)


def test_sem_login_nao_valida(client, base):
    r = client.post(f"/api/creditos/{base['cid']}/validacao", json={"aprovado": True, "justificativa": JUST})
    assert r.status_code == 401


@pytest.mark.parametrize("corpo", [
    {"aprovado": True},
    {"aprovado": True, "justificativa": ""},
    {"aprovado": True, "justificativa": "     ok      "},
    {"aprovado": True, "justificativa": "x" * 2001},
    {"justificativa": JUST},
    {"aprovado": "talvez", "justificativa": JUST},
])
def test_justificativa_e_decisao_validadas(client, base, corpo):
    r = client.post(f"/api/creditos/{base['cid']}/validacao", headers=base["aud"]["headers"], json=corpo)
    assert r.status_code == 422 and r.json()["codigo"] == "DADOS_INVALIDOS"


def test_credito_inexistente(client, base):
    r = client.post("/api/creditos/999999/validacao", headers=base["aud"]["headers"],
                    json={"aprovado": True, "justificativa": JUST})
    assert r.status_code == 404


def test_decisao_e_unica(client, base):
    assert _validar(client, base).status_code == 200
    for aprovado in (True, False):
        r = _validar(client, base, aprovado=aprovado)
        assert r.status_code == 409 and r.json()["codigo"] == "VALIDACAO_ENCERRADA"
    assert len(client.get("/api/validacoes", headers=base["aud"]["headers"]).json()) == 1


def test_decisoes_simultaneas_so_uma_vale(client, base, fabrica):
    outro = fabrica.usuario("AUDITOR")
    with ThreadPoolExecutor(max_workers=2) as ex:
        respostas = list(ex.map(lambda q: _validar(client, base, aprovado=q is outro, quem=q), [base["aud"], outro]))
    assert sorted(r.status_code for r in respostas) == [200, 409], [r.text for r in respostas]
    assert len(client.get("/api/validacoes", headers=base["aud"]["headers"]).json()) == 1


def test_projeto_suspenso_nao_tem_credito_aprovado(client, base):
    adm = _admin(client)
    s = client.post(f"/api/projetos/{base['projeto']['id_projeto']}/situacao", headers=adm["headers"], json={"status": "SUSPENSO"})
    assert s.status_code == 200, s.text
    r = _validar(client, base)
    assert r.status_code == 400 and r.json()["codigo"] == "PROJETO_NAO_APROVADO"
    assert _validar(client, base, aprovado=False).status_code == 200


def test_historico_do_credito_por_perfil(client, base, fabrica):
    _validar(client, base)
    url = f"/api/creditos/{base['cid']}/validacoes"
    for quem in (base["v"], base["aud"], _admin(client)):
        r = client.get(url, headers=quem["headers"])
        assert r.status_code == 200 and len(r.json()) == 1
    assert client.get(url, headers=fabrica.usuario("COMPRADOR")["headers"]).status_code == 404
    assert client.get("/api/validacoes", headers=base["v"]["headers"]).status_code == 403


@pytest.mark.parametrize("comando", ["UPDATE log_auditoria SET detalhes = NULL WHERE id_log = %s",
                                     "DELETE FROM log_auditoria WHERE id_log = %s"])
def test_decisao_registrada_e_imutavel(client, base, comando):
    _validar(client, base)
    id_log = client.get("/api/validacoes", headers=base["aud"]["headers"]).json()[0]["id_log"]
    with conectar(TEST_DB) as conn, conn.cursor() as cur, pytest.raises(pymysql.err.OperationalError) as erro:
        cur.execute(comando, (id_log,))
    assert erro.value.args[0] == 1644
    ev = client.get("/api/validacoes", headers=base["aud"]["headers"]).json()[0]
    assert ev["detalhes"]["justificativa"] == JUST
