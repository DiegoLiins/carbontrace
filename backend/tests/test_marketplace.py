"""Prompt 10 — Marketplace: compra válida e inválida, duplicidade, concorrência, rollback e integridade do banco."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pymysql
import pytest

from app.services import ledger, transacoes
from tests.conftest import TEST_DB, auditar, comprar, conectar, executar


def valor(sql: str, *args):
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone()[0]


def saldo(client, usuario) -> Decimal:
    carteira = client.get("/api/carteira", headers=usuario["headers"]).json()
    return sum((Decimal(c["quantidade_disponivel"]) for c in carteira), Decimal("0"))


def anuncio(client, cenario) -> dict:
    return next(o for o in client.get("/api/ofertas", headers=cenario["comprador"]["headers"]).json()
                if o["id_oferta"] == cenario["oferta"]["id_oferta"])


def test_compra_valida_registra_transacao_e_historico(client, cenario):
    o = anuncio(client, cenario)
    assert o["credito"]["situacao"] == "VALIDADO" and o["credito"]["projeto"]["id_projeto"] == cenario["projeto"]["id_projeto"]
    r = comprar(client, cenario, "10")
    assert r.status_code == 201, r.text
    t = r.json()
    assert t["status"] == "PENDENTE" and Decimal(t["valor_total"]) == Decimal("500")
    o = anuncio(client, cenario)
    assert Decimal(o["quantidade_em_pedidos"]) == 10 and Decimal(o["quantidade_livre"]) == 50
    assert saldo(client, cenario["comprador"]) == 0

    assert auditar(client, cenario, t["id_transacao"]).json()["status"] == "CONCLUIDA"
    assert saldo(client, cenario["comprador"]) == 10 and saldo(client, cenario["vendedor"]) == 90
    o = anuncio(client, cenario)
    assert Decimal(o["quantidade_restante"]) == 50 and Decimal(o["quantidade_em_pedidos"]) == 0

    compras = client.get("/api/transacoes?papel=compras", headers=cenario["comprador"]["headers"]).json()
    vendas = client.get("/api/transacoes?papel=vendas", headers=cenario["vendedor"]["headers"]).json()
    assert [x["id_transacao"] for x in compras] == [t["id_transacao"]] == [x["id_transacao"] for x in vendas]
    assert client.get("/api/transacoes?papel=vendas", headers=cenario["comprador"]["headers"]).json() == []
    movs = client.get(f"/api/creditos/{cenario['credito']['id_credito']}/movimentacoes",
                      headers=cenario["comprador"]["headers"]).json()
    assert any(m["tipo"] == "COMPRA_VENDA" and m["hash"] for m in movs)


def test_compra_invalida(client, cenario, fabrica):
    oid = cenario["oferta"]["id_oferta"]
    corpo = {"id_oferta": oid, "quantidade": "1", "preco_esperado": "50.00"}
    assert client.post("/api/transacoes/compras", json=corpo).status_code == 401
    for perfil in ("ADMINISTRADOR", "AUDITOR", "CERTIFICADORA"):
        r = client.post("/api/transacoes/compras", headers=fabrica.usuario(perfil)["headers"], json=corpo)
        assert r.status_code == 403, perfil
    pendente = fabrica.usuario("COMPRADOR", id_empresa=fabrica.empresa("PENDENTE"))
    r = client.post("/api/transacoes/compras", headers=pendente["headers"], json=corpo)
    assert r.status_code == 400 and r.json()["codigo"] == "EMPRESA_INATIVA"
    for qtd in ("0", "-5", "abc"):
        assert comprar(client, cenario, qtd).status_code == 422, qtd
    r = client.post("/api/transacoes/compras", headers=cenario["comprador"]["headers"], json={**corpo, "id_oferta": 999999})
    assert r.status_code == 404
    r = client.post("/api/transacoes/compras", headers=cenario["comprador"]["headers"], json={**corpo, "preco_esperado": "49.99"})
    assert r.json()["codigo"] == "PRECO_ALTERADO"
    assert comprar(client, cenario, "60.0001").json()["codigo"] == "SALDO_INSUFICIENTE"
    assert comprar(client, cenario, "1", comprador=cenario["vendedor"]).status_code == 400
    assert client.post(f"/api/ofertas/{oid}/cancelar", headers=cenario["vendedor"]["headers"]).status_code == 200
    r = comprar(client, cenario, "1")
    assert r.status_code == 409 and r.json()["codigo"] == "OFERTA_INDISPONIVEL"
    assert valor("SELECT COUNT(*) FROM transacao WHERE id_oferta = %s", oid) == 0


def test_so_vendedor_anuncia(client, cenario):
    t = comprar(client, cenario, "10").json()
    auditar(client, cenario, t["id_transacao"])
    r = client.post("/api/ofertas", headers=cenario["comprador"]["headers"],
                    json={"id_credito": cenario["credito"]["id_credito"], "quantidade": "5", "preco_tco2e": "60.00"})
    assert r.status_code == 403
    r = client.post(f"/api/ofertas/{cenario['oferta']['id_oferta']}/cancelar", headers=cenario["comprador"]["headers"])
    assert r.status_code == 403


def test_marketplace_so_lista_creditos_validados(client, cenario):
    empresa = cenario["vendedor"]["id_empresa"]
    cid = executar("INSERT INTO credito (id_projeto, codigo_rastreabilidade, quantidade_tco2e, origem_emissao, data_emissao, "
                   "status) VALUES (%s, 'LEGADO-MKT', 30, 'APROVACAO_PROJETO', CURDATE(), 'DISPONIVEL')",
                   cenario["projeto"]["id_projeto"])
    executar("INSERT INTO carteira_credito (id_empresa, id_credito, quantidade_disponivel, quantidade_bloqueada) "
             "VALUES (%s, %s, 30, 0)", empresa, cid)
    oid = executar("INSERT INTO oferta (id_empresa, id_credito, id_usuario, quantidade_ofertada, quantidade_restante, "
                   "preco_tco2e, status, criado_em) VALUES (%s, %s, %s, 30, 30, 10, 'ATIVA', NOW())",
                   empresa, cid, cenario["vendedor"]["id"])
    ids = {o["id_oferta"] for o in client.get("/api/ofertas", headers=cenario["comprador"]["headers"]).json()}
    assert cenario["oferta"]["id_oferta"] in ids and oid not in ids
    r = client.post("/api/transacoes/compras", headers=cenario["comprador"]["headers"],
                    json={"id_oferta": oid, "quantidade": "1", "preco_esperado": "10.00"})
    assert r.status_code == 400 and r.json()["codigo"] == "CREDITO_NAO_VALIDADO"


def test_mesma_empresa_faz_varios_pedidos_no_mesmo_anuncio(client, cenario, monkeypatch):
    assert comprar(client, cenario, "10").status_code == 201
    assert comprar(client, cenario, "12").status_code == 201
    r = comprar(client, cenario, "10")
    assert r.status_code == 409 and r.json()["codigo"] == "PEDIDO_DUPLICADO"
    monkeypatch.setattr(transacoes, "JANELA_PEDIDO_DUPLICADO", 0)
    assert comprar(client, cenario, "10").status_code == 201
    assert Decimal(anuncio(client, cenario)["quantidade_livre"]) == 28
    r = comprar(client, cenario, "29")
    assert r.status_code == 400 and r.json()["codigo"] == "SALDO_INSUFICIENTE"


def test_pedidos_pendentes_nao_ultrapassam_o_anuncio(client, cenario, fabrica):
    a, b, c = (fabrica.usuario("COMPRADOR") for _ in range(3))
    assert comprar(client, cenario, "50", comprador=a).status_code == 201
    r = comprar(client, cenario, "20", comprador=b)
    assert r.status_code == 400 and r.json()["codigo"] == "SALDO_INSUFICIENTE"
    assert comprar(client, cenario, "10", comprador=b).status_code == 201
    assert comprar(client, cenario, "0.0001", comprador=c).status_code == 400
    assert Decimal(anuncio(client, cenario)["quantidade_livre"]) == 0


def test_pedidos_simultaneos_respeitam_o_anuncio(client, cenario, fabrica):
    compradores = [fabrica.usuario("COMPRADOR") for _ in range(5)]
    with ThreadPoolExecutor(max_workers=5) as ex:
        respostas = list(ex.map(lambda u: comprar(client, cenario, "20", comprador=u), compradores))
    assert sorted(r.status_code for r in respostas) == [201, 201, 201, 400, 400], [r.text for r in respostas]
    total = valor("SELECT SUM(i.quantidade) FROM item_transacao i JOIN transacao t USING (id_transacao) "
                  "WHERE t.id_oferta = %s AND t.status = 'PENDENTE'", cenario["oferta"]["id_oferta"])
    assert total == Decimal("60")


def test_clique_duplo_simultaneo_gera_um_pedido(client, cenario):
    with ThreadPoolExecutor(max_workers=2) as ex:
        respostas = list(ex.map(lambda _: comprar(client, cenario, "10"), range(2)))
    assert sorted(r.status_code for r in respostas) == [201, 409], [r.text for r in respostas]
    assert valor("SELECT COUNT(*) FROM transacao WHERE id_oferta = %s", cenario["oferta"]["id_oferta"]) == 1


def test_rollback_quando_falha_ao_gravar_o_ledger(client, cenario, monkeypatch):
    t = comprar(client, cenario, "10").json()

    def falha(*_):
        raise RuntimeError("falha simulada no ledger")

    monkeypatch.setattr(ledger, "registrar", falha)
    with pytest.raises(RuntimeError):
        auditar(client, cenario, t["id_transacao"])
    monkeypatch.undo()

    tid = t["id_transacao"]
    assert client.get(f"/api/transacoes/{tid}", headers=cenario["comprador"]["headers"]).json()["status"] == "PENDENTE"
    assert saldo(client, cenario["comprador"]) == 0 and saldo(client, cenario["vendedor"]) == 100
    assert Decimal(anuncio(client, cenario)["quantidade_restante"]) == 60
    assert valor("SELECT COUNT(*) FROM auditoria_transacao WHERE id_transacao = %s", tid) == 0
    assert valor("SELECT COUNT(*) FROM historico_ledger") == 0
    assert valor("SELECT COUNT(*) FROM log_auditoria WHERE acao = 'AUDITAR_TRANSACAO' AND id_registro_afetado = %s",
                 str(tid)) == 0
    assert auditar(client, cenario, tid).json()["status"] == "CONCLUIDA"
    assert saldo(client, cenario["comprador"]) == 10


def test_rollback_quando_falha_ao_registrar_o_pedido(client, cenario, monkeypatch):
    def falha(*_, **__):
        raise RuntimeError("falha simulada no log")

    monkeypatch.setattr(transacoes, "registrar_log", falha)
    with pytest.raises(RuntimeError):
        comprar(client, cenario, "10")
    monkeypatch.undo()
    assert valor("SELECT COUNT(*) FROM transacao WHERE id_oferta = %s", cenario["oferta"]["id_oferta"]) == 0
    assert valor("SELECT COUNT(*) FROM item_transacao") == 0
    assert comprar(client, cenario, "10").status_code == 201


def test_banco_barra_saldo_negativo_e_venda_duplicada(client, cenario):
    """Mesmo sem o backend, as regras do MySQL impedem vender o que não existe ou alterar uma venda concluída."""
    t = comprar(client, cenario, "10").json()
    auditar(client, cenario, t["id_transacao"])
    empresa, cid, oid = cenario["vendedor"]["id_empresa"], cenario["credito"]["id_credito"], cenario["oferta"]["id_oferta"]
    with pytest.raises(pymysql.err.MySQLError):
        executar("UPDATE carteira_credito SET quantidade_disponivel = quantidade_disponivel - 1000 "
                 "WHERE id_empresa = %s AND id_credito = %s", empresa, cid)
    with pytest.raises(pymysql.err.MySQLError):
        executar("UPDATE oferta SET quantidade_restante = quantidade_restante - 1000 WHERE id_oferta = %s", oid)
    with pytest.raises(pymysql.err.MySQLError):
        executar("INSERT INTO item_transacao (id_transacao, id_credito, quantidade, preco_unitario) VALUES (%s, %s, 10, 50)",
                 t["id_transacao"], cid)
    with pytest.raises(pymysql.err.MySQLError):
        executar("UPDATE transacao SET status = 'PENDENTE' WHERE id_transacao = %s", t["id_transacao"])
    assert saldo(client, cenario["vendedor"]) == 90 and saldo(client, cenario["comprador"]) == 10


def test_dados_da_vitrine_e_do_comprovante(client, cenario):
    o = anuncio(client, cenario)
    assert {"localizacao", "certificadora"} <= o["credito"]["projeto"].keys()
    assert o["credito"]["projeto"]["certificadora"]["nome"]
    t = comprar(client, cenario, "5").json()
    assert t["itens"][0]["credito"]["projeto"]["id_projeto"] == cenario["projeto"]["id_projeto"]
    auditar(client, cenario, t["id_transacao"])
    v = client.get(f"/api/ledger/transacoes/{t['id_transacao']}", headers=cenario["comprador"]["headers"]).json()
    assert v["registrado"] and v["integro"] and len(v["hash_atual"]) == 64
