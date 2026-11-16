"""Prompt 09 — Origem, quantidade, situação, disponibilidade e movimentações dos créditos."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from tests.conftest import auditar, comprar, executar, projeto_aprovado

JUST = "Evidências e medições conferidas em campo"


def _validar(client, auditor, cid, aprovado=True):
    return client.post(f"/api/creditos/{cid}/validacao", headers=auditor["headers"],
                       json={"aprovado": aprovado, "justificativa": JUST})


def _ids(client, usuario, query=""):
    return {c["id_credito"] for c in client.get(f"/api/creditos{query}", headers=usuario["headers"]).json()}


def _admin(client):
    r = client.post("/api/auth/login", json={"email": "admin@carbontrace.com", "senha": "Admin@12345"})
    return {"headers": {"Authorization": f"Bearer {r.json()['access_token']}"}}


def _monitoramento(client, v, cert, pid, remocao="30", emissao="5", inicio="2025-01-01", fim="2025-06-30"):
    m = client.post(f"/api/projetos/{pid}/monitoramentos", headers=v["headers"],
                    json={"periodo_inicio": inicio, "periodo_fim": fim}).json()
    for tipo, qtd in (("REMOCAO", remocao), ("EMISSAO", emissao)):
        client.post(f"/api/monitoramentos/{m['id_monitoramento']}/registros", headers=v["headers"],
                    json={"tipo": tipo, "quantidade_tco2e": qtd, "data_registro": inicio})
    client.post(f"/api/monitoramentos/{m['id_monitoramento']}/concluir", headers=v["headers"])
    r = client.post(f"/api/monitoramentos/{m['id_monitoramento']}/decisao", headers=cert["headers"], json={"aprovado": True})
    assert r.status_code == 200, r.text
    return m["id_monitoramento"], r.json()["credito"]


@pytest.fixture
def base(client, fabrica):
    v, cert, aud = fabrica.usuario("VENDEDOR"), fabrica.usuario("CERTIFICADORA"), fabrica.usuario("AUDITOR")
    projeto, credito = projeto_aprovado(client, v, cert, fabrica.metodologia())
    return {"v": v, "cert": cert, "aud": aud, "pid": projeto["id_projeto"], "credito": credito}


def _legado(base, quantidade="40"):
    """Crédito inserido direto no banco, sem decisão do auditor, com saldo já disponível."""
    cid = executar("INSERT INTO credito (id_projeto, codigo_rastreabilidade, quantidade_tco2e, origem_emissao, data_emissao, "
                   "status) VALUES (%s, %s, %s, 'APROVACAO_PROJETO', CURDATE(), 'DISPONIVEL')",
                   base["pid"], f"LEGADO-{base['pid']}-{quantidade}", quantidade)
    executar("INSERT INTO carteira_credito (id_empresa, id_credito, quantidade_disponivel, quantidade_bloqueada) "
             "VALUES (%s, %s, %s, 0)", base["v"]["id_empresa"], cid, quantidade)
    return cid


def test_origem_e_quantidade(client, base):
    c = base["credito"]
    assert c["origem_emissao"] == "APROVACAO_PROJETO" and c["id_monitoramento"] is None
    assert Decimal(c["quantidade_tco2e"]) == Decimal("100") and c["id_projeto"] == base["pid"]
    id_mon, m = _monitoramento(client, base["v"], base["cert"], base["pid"])
    assert m["origem_emissao"] == "MONITORAMENTO" and m["id_monitoramento"] == id_mon
    assert Decimal(m["quantidade_tco2e"]) == Decimal("25")
    assert _ids(client, base["v"], "?origem=MONITORAMENTO") >= {m["id_credito"]}
    assert c["id_credito"] not in _ids(client, base["v"], "?origem=MONITORAMENTO")
    assert c["id_credito"] in _ids(client, base["v"], f"?origem=APROVACAO_PROJETO&id_projeto={base['pid']}")


def test_monitoramento_sem_saldo_liquido_nao_gera_credito(client, base):
    _, credito = _monitoramento(client, base["v"], base["cert"], base["pid"], remocao="5", emissao="5")
    assert credito is None


def test_situacao_de_cada_credito(client, base, fabrica):
    cid = base["credito"]["id_credito"]
    _, m = _monitoramento(client, base["v"], base["cert"], base["pid"])
    _, m2 = _monitoramento(client, base["v"], base["cert"], base["pid"], remocao="12", emissao="2",
                           inicio="2025-07-01", fim="2025-12-31")
    assert base["credito"]["situacao"] == "PENDENTE_VALIDACAO"
    assert _validar(client, base["aud"], cid).json()["situacao"] == "VALIDADO"
    assert _validar(client, base["aud"], m["id_credito"], aprovado=False).json()["situacao"] == "REPROVADO"
    r = client.post(f"/api/creditos/{m2['id_credito']}/cancelar", headers=_admin(client)["headers"])
    assert r.status_code == 200 and r.json()["situacao"] == "CANCELADO" and r.json()["validacao"] is None
    q = f"&id_projeto={base['pid']}"
    assert _ids(client, base["v"], "?situacao=VALIDADO" + q) == {cid}
    assert _ids(client, base["v"], "?situacao=REPROVADO" + q) == {m["id_credito"]}
    assert _ids(client, base["v"], "?situacao=CANCELADO" + q) == {m2["id_credito"]}
    assert _ids(client, base["v"], "?situacao=PENDENTE_VALIDACAO" + q) == set()
    assert client.get("/api/creditos?situacao=INVENTADA", headers=base["v"]["headers"]).status_code == 422


def test_disponiveis_so_validados_com_saldo(client, base):
    cid, q = base["credito"]["id_credito"], f"?disponiveis=true&id_projeto={base['pid']}"
    assert _ids(client, base["v"], q) == set()
    _validar(client, base["aud"], cid)
    assert _ids(client, base["v"], q) == {cid}
    r = client.post(f"/api/creditos/{cid}/cancelar", headers=_admin(client)["headers"])
    assert r.status_code == 200
    assert _ids(client, base["v"], q) == set()


def test_resumo_de_quantidades(client, base, cenario):
    pend = client.get(f"/api/creditos/{base['credito']['id_credito']}/resumo", headers=base["v"]["headers"]).json()
    assert pend["situacao"] == "PENDENTE_VALIDACAO" and not pend["disponivel_para_venda"]
    assert Decimal(pend["bloqueado"]) == 100 and Decimal(pend["disponivel"]) == 0 and pend["integro"]

    t = comprar(client, cenario, "10").json()
    assert auditar(client, cenario, t["id_transacao"]).status_code == 200
    r = client.get(f"/api/creditos/{cenario['credito']['id_credito']}/resumo", headers=cenario["comprador"]["headers"]).json()
    assert r["situacao"] == "VALIDADO" and r["disponivel_para_venda"] and r["integro"]
    assert Decimal(r["emitido"]) == 100 and Decimal(r["disponivel"]) == 100 and Decimal(r["bloqueado"]) == 0
    assert Decimal(r["anunciado"]) == 50 and Decimal(r["na_emissora"]) == 90 and Decimal(r["em_outras_empresas"]) == 10
    assert r["empresas_com_saldo"] == 2


def test_movimentacoes_rastreiam_o_credito(client, cenario, fabrica):
    cid = cenario["credito"]["id_credito"]
    t = comprar(client, cenario, "10").json()
    auditar(client, cenario, t["id_transacao"])
    reprovada = comprar(client, cenario, "5").json()
    auditar(client, cenario, reprovada["id_transacao"], "REPROVADA")
    tr = client.post("/api/transacoes/transferencias", headers=cenario["vendedor"]["headers"],
                     json={"id_credito": cid, "id_empresa_destino": fabrica.empresa(), "quantidade": "3"}).json()

    ev = client.get(f"/api/creditos/{cid}/movimentacoes", headers=cenario["vendedor"]["headers"]).json()
    assert [e["tipo"] for e in ev][:2] == ["EMISSAO", "VALIDACAO_APROVADA"]
    assert ev[0]["empresa_destino"]["id_empresa"] == cenario["vendedor"]["id_empresa"]
    assert ev[1]["usuario"]["perfil"] == "AUDITOR" and ev[1]["descricao"]
    assert any(e["tipo"] == "ANUNCIO" and e["id_oferta"] == cenario["oferta"]["id_oferta"] for e in ev)
    por_id = {e["id_transacao"]: e for e in ev if e["id_transacao"]}
    assert por_id[t["id_transacao"]]["status"] == "CONCLUIDA" and len(por_id[t["id_transacao"]]["hash"]) == 64
    assert Decimal(por_id[t["id_transacao"]]["quantidade"]) == 10
    assert por_id[reprovada["id_transacao"]]["status"] == "CANCELADA" and por_id[reprovada["id_transacao"]]["hash"] is None
    assert por_id[tr["id_transacao"]]["tipo"] == "TRANSFERENCIA" and por_id[tr["id_transacao"]]["status"] == "PENDENTE"

    comprador = client.get(f"/api/creditos/{cid}/movimentacoes", headers=cenario["comprador"]["headers"]).json()
    assert {e["id_transacao"] for e in comprador if e["id_transacao"]} == {t["id_transacao"], reprovada["id_transacao"]}
    outro = client.get(f"/api/creditos/{cid}/movimentacoes", headers=fabrica.usuario("COMPRADOR")["headers"]).json()
    assert not [e for e in outro if e["id_transacao"]] and outro[0]["tipo"] == "EMISSAO"
    validacao = next(e for e in outro if e["tipo"] == "VALIDACAO_APROVADA")
    assert validacao["descricao"] is None and validacao["usuario"] is None
    auditor = client.get(f"/api/creditos/{cid}/movimentacoes", headers=cenario["auditor"]["headers"]).json()
    assert len([e for e in auditor if e["id_transacao"]]) == 3


def test_anuncio_cancelado_aparece_no_historico(client, cenario):
    o = cenario["oferta"]["id_oferta"]
    assert client.post(f"/api/ofertas/{o}/cancelar", headers=cenario["vendedor"]["headers"]).status_code == 200
    ev = client.get(f"/api/creditos/{cenario['credito']['id_credito']}/movimentacoes", headers=cenario["vendedor"]["headers"]).json()
    assert any(e["tipo"] == "ANUNCIO_CANCELADO" and e["id_oferta"] == o for e in ev)


def test_credito_sem_registro_de_validacao_fica_fora_do_mercado(client, base, fabrica):
    cid = _legado(base)
    c = client.get(f"/api/creditos/{cid}", headers=base["v"]["headers"]).json()
    assert c["situacao"] == "PENDENTE_VALIDACAO"
    assert cid in {x["id_credito"] for x in client.get("/api/validacoes/pendentes", headers=base["aud"]["headers"]).json()}
    o = client.post("/api/ofertas", headers=base["v"]["headers"], json={"id_credito": cid, "quantidade": "5", "preco_tco2e": "30.00"})
    assert o.status_code == 400 and o.json()["codigo"] == "CREDITO_NAO_VALIDADO"
    t = client.post("/api/transacoes/transferencias", headers=base["v"]["headers"],
                    json={"id_credito": cid, "id_empresa_destino": fabrica.empresa(), "quantidade": "5"})
    assert t.status_code == 400 and t.json()["codigo"] == "CREDITO_NAO_VALIDADO"

    r = _validar(client, base["aud"], cid)
    assert r.status_code == 200 and r.json()["situacao"] == "VALIDADO"
    assert _validar(client, base["aud"], cid).status_code == 409
    o = client.post("/api/ofertas", headers=base["v"]["headers"], json={"id_credito": cid, "quantidade": "5", "preco_tco2e": "30.00"})
    assert o.status_code == 201, o.text


def test_anuncio_legado_de_credito_nao_validado_nao_e_vendido(client, base, fabrica):
    cid = _legado(base)
    oid = executar("INSERT INTO oferta (id_empresa, id_credito, id_usuario, quantidade_ofertada, quantidade_restante, "
                   "preco_tco2e, status) VALUES (%s, %s, %s, 10, 10, 20.00, 'ATIVA')", base["v"]["id_empresa"], cid, base["v"]["id"])
    comprador = fabrica.usuario("COMPRADOR")
    r = client.post("/api/transacoes/compras", headers=comprador["headers"],
                    json={"id_oferta": oid, "quantidade": "1", "preco_esperado": "20.00"})
    assert r.status_code == 400 and r.json()["codigo"] == "CREDITO_NAO_VALIDADO"
    assert _validar(client, base["aud"], cid, aprovado=False).status_code == 200
    ofertas = client.get("/api/ofertas/minhas", headers=base["v"]["headers"]).json()
    assert next(o for o in ofertas if o["id_oferta"] == oid)["status"] == "CANCELADA"


def test_decisoes_simultaneas_em_credito_sem_bloqueio(client, base, fabrica):
    cid, outro = _legado(base), fabrica.usuario("AUDITOR")
    with ThreadPoolExecutor(max_workers=2) as ex:
        respostas = list(ex.map(lambda a: _validar(client, a, cid, aprovado=a is outro), [base["aud"], outro]))
    assert sorted(r.status_code for r in respostas) == [200, 409], [r.text for r in respostas]
    assert len(client.get(f"/api/creditos/{cid}/validacoes", headers=base["aud"]["headers"]).json()) == 1


def test_credito_inexistente(client, base):
    for rota in ("resumo", "movimentacoes"):
        assert client.get(f"/api/creditos/999999/{rota}", headers=base["v"]["headers"]).status_code == 404
    assert client.get(f"/api/creditos/{base['credito']['id_credito']}/resumo").status_code == 401
