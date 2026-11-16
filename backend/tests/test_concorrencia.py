"""RF06 — Venda dupla e consumo concorrente de saldo."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from tests.conftest import auditar, comprar


def test_duas_aprovacoes_simultaneas_da_mesma_transacao(client, cenario):
    t = comprar(client, cenario, "10").json()
    with ThreadPoolExecutor(max_workers=2) as ex:
        respostas = list(ex.map(lambda _: auditar(client, cenario, t["id_transacao"]), range(2)))
    codigos = sorted(r.status_code for r in respostas)
    assert codigos == [200, 409], [r.text for r in respostas]
    carteira = client.get("/api/carteira", headers=cenario["comprador"]["headers"]).json()
    assert Decimal(carteira[0]["quantidade_disponivel"]) == Decimal("10")


def test_aprovacoes_concorrentes_nao_vendem_alem_do_anuncio(client, cenario, fabrica):
    """Três pedidos de 20 sobre um anúncio de 60; o vendedor transfere 60 antes da auditoria e o anúncio cai para 40."""
    compradores = [fabrica.usuario("COMPRADOR") for _ in range(3)]
    ids = [comprar(client, cenario, "20", comprador=c).json()["id_transacao"] for c in compradores]
    tr = client.post("/api/transacoes/transferencias", headers=cenario["vendedor"]["headers"], json={
        "id_credito": cenario["credito"]["id_credito"], "id_empresa_destino": fabrica.empresa(), "quantidade": "60"})
    assert tr.status_code == 201, tr.text
    assert auditar(client, cenario, tr.json()["id_transacao"]).status_code == 200
    with ThreadPoolExecutor(max_workers=3) as ex:
        respostas = list(ex.map(lambda i: auditar(client, cenario, i), ids))
    assert sorted(r.status_code for r in respostas) == [200, 200, 409], [r.text for r in respostas]
    oferta = client.get("/api/ofertas/minhas", headers=cenario["vendedor"]["headers"]).json()[0]
    assert Decimal(oferta["quantidade_restante"]) == Decimal("0") and oferta["status"] == "ENCERRADA"
    carteira = client.get("/api/carteira", headers=cenario["vendedor"]["headers"]).json()[0]
    assert Decimal(carteira["quantidade_disponivel"]) == Decimal("0")
    falhou = next(r for r in respostas if r.status_code == 409)
    assert falhou.json()["codigo"] == "SALDO_INSUFICIENTE"


def test_ledger_consistente_apos_aprovacoes_paralelas(client, cenario, fabrica):
    compradores = [fabrica.usuario("COMPRADOR") for _ in range(4)]
    ids = [comprar(client, cenario, "5", comprador=c).json()["id_transacao"] for c in compradores]
    with ThreadPoolExecutor(max_workers=4) as ex:
        assert all(r.status_code == 200 for r in ex.map(lambda i: auditar(client, cenario, i), ids))
    v = client.post("/api/ledger/verificar", headers=cenario["auditor"]["headers"]).json()
    assert v["integro"] and v["total_registros"] == 4, v
