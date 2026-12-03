"""Simpósio: verificação pública do HASH (QR Code do certificado) e painel ao vivo das compras dos avaliadores."""

from decimal import Decimal

from tests.conftest import auditar, comprar
from tests.test_avaliadores import cabecalho, entrar


def test_verificacao_publica_do_hash_sem_login(client, cenario):
    t = comprar(client, cenario, "4").json()
    auditar(client, cenario, t["id_transacao"])
    hash_ = client.get(f"/api/ledger/transacoes/{t['id_transacao']}", headers=cenario["comprador"]["headers"]).json()["hash_atual"]
    r = client.get(f"/api/verificar/{hash_.upper()}")
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["integro"] is True and v["status"] == "CONCLUIDA" and v["hash_atual"] == hash_
    assert v["id_transacao"] == t["id_transacao"] and Decimal(v["quantidade_total"]) == Decimal("4")
    assert v["data_auditoria"] and v["itens"][0]["codigo_rastreabilidade"]
    assert "@" not in r.text and "cpf" not in r.text


def test_verificacao_publica_hash_inexistente_ou_invalido(client):
    assert client.get(f"/api/verificar/{'0' * 64}").status_code == 404
    assert client.get("/api/verificar/nao-e-hash").status_code == 422
    assert client.get(f"/api/verificar/{'g' * 64}").status_code == 422


def test_painel_so_para_auditor_e_administrador(client, cenario):
    assert client.get("/api/painel/simposio").status_code == 401
    assert client.get("/api/painel/simposio", headers=cenario["comprador"]["headers"]).status_code == 403
    assert client.get("/api/painel/simposio", headers=cenario["auditor"]["headers"]).status_code == 200


def test_painel_acompanha_compras_dos_avaliadores(client, cenario):
    antes = client.get("/api/painel/simposio", headers=cenario["auditor"]["headers"]).json()
    a = entrar(client, "painel@teste.com")
    t = comprar(client, cenario, "3", comprador={"headers": cabecalho(a)}).json()
    p = client.get("/api/painel/simposio", headers=cenario["auditor"]["headers"]).json()
    assert p["avaliadores"] == antes["avaliadores"] + 1 and p["em_auditoria"] == antes["em_auditoria"] + 1
    assert p["ultimas"][0]["id_transacao"] == t["id_transacao"] and p["ultimas"][0]["status"] == "PENDENTE"
    assert any(f["id_transacao"] == t["id_transacao"] for f in p["fila"])
    auditar(client, cenario, t["id_transacao"])
    p = client.get("/api/painel/simposio", headers=cenario["auditor"]["headers"]).json()
    assert p["compras_concluidas"] == antes["compras_concluidas"] + 1
    assert Decimal(p["tco2e_compensadas"]) == Decimal(antes["tco2e_compensadas"]) + 3
    assert p["em_auditoria"] == antes["em_auditoria"]
