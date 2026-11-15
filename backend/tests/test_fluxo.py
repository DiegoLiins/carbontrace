"""Aceitação: projeto → certificação → crédito → anúncio → compra → auditoria → saldo."""

from decimal import Decimal

from tests.conftest import auditar, comprar, executar


def _saldo(client, usuario, id_credito) -> Decimal:
    for c in client.get("/api/carteira", headers=usuario["headers"]).json():
        if c["credito"]["id_credito"] == id_credito:
            return Decimal(c["quantidade_disponivel"])
    return Decimal("0")


def test_aprovacao_do_projeto_emite_credito_na_carteira(client, cenario):
    assert cenario["projeto"]["status"] == "APROVADO"
    assert cenario["credito"]["origem_emissao"] == "APROVACAO_PROJETO"
    assert _saldo(client, cenario["vendedor"], cenario["credito"]["id_credito"]) == Decimal("100")


def test_compra_fica_pendente_ate_auditoria_e_nao_move_saldo(client, cenario):
    t = comprar(client, cenario)
    assert t.status_code == 201, t.text
    assert t.json()["status"] == "PENDENTE"
    assert t.json()["valor_total"] == "500.00"
    assert _saldo(client, cenario["vendedor"], cenario["credito"]["id_credito"]) == Decimal("100")
    assert _saldo(client, cenario["comprador"], cenario["credito"]["id_credito"]) == Decimal("0")


def test_aprovacao_do_auditor_conclui_e_move_saldo(client, cenario):
    t = comprar(client, cenario).json()
    r = auditar(client, cenario, t["id_transacao"])
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["status"] == "CONCLUIDA"
    assert corpo["auditorias"][0]["resultado"] == "APROVADA"
    id_c = cenario["credito"]["id_credito"]
    assert _saldo(client, cenario["vendedor"], id_c) == Decimal("90")
    assert _saldo(client, cenario["comprador"], id_c) == Decimal("10")
    oferta = client.get("/api/ofertas", headers=cenario["comprador"]["headers"]).json()[0]
    assert Decimal(oferta["quantidade_restante"]) == Decimal("50")
    v = client.get(f"/api/ledger/transacoes/{t['id_transacao']}", headers=cenario["comprador"]["headers"]).json()
    assert v["registrado"] and v["integro"], v


def test_reprovacao_cancela_sem_mover_saldo(client, cenario):
    t = comprar(client, cenario).json()
    r = auditar(client, cenario, t["id_transacao"], "REPROVADA")
    assert r.json()["status"] == "CANCELADA"
    assert _saldo(client, cenario["vendedor"], cenario["credito"]["id_credito"]) == Decimal("100")


def test_transacao_auditada_nao_pode_ser_auditada_de_novo(client, cenario):
    t = comprar(client, cenario).json()
    assert auditar(client, cenario, t["id_transacao"]).status_code == 200
    r = auditar(client, cenario, t["id_transacao"], "REPROVADA")
    assert r.status_code == 409


def test_compra_com_preco_diferente_e_rejeitada(client, cenario):
    r = client.post("/api/transacoes/compras", headers=cenario["comprador"]["headers"], json={
        "id_oferta": cenario["oferta"]["id_oferta"], "quantidade": "1", "preco_esperado": "40.00"})
    assert r.status_code == 409 and r.json()["codigo"] == "PRECO_ALTERADO"


def test_compra_acima_do_anuncio_e_anuncio_acima_do_saldo(client, cenario):
    assert comprar(client, cenario, "61").status_code == 400
    r = client.post("/api/ofertas", headers=cenario["vendedor"]["headers"],
                    json={"id_credito": cenario["credito"]["id_credito"], "quantidade": "41", "preco_tco2e": "10.00"})
    assert r.status_code == 400 and r.json()["codigo"] == "SALDO_INSUFICIENTE"


def test_vendedor_nao_compra_proprio_anuncio(client, cenario):
    assert comprar(client, cenario, comprador=cenario["vendedor"]).status_code == 400


def test_monitoramento_aprovado_emite_credito_pelo_saldo_liquido(client, cenario):
    v, cert = cenario["vendedor"], cenario["certificadora"]
    pid = cenario["projeto"]["id_projeto"]
    m = client.post(f"/api/projetos/{pid}/monitoramentos", headers=v["headers"],
                    json={"periodo_inicio": "2025-01-01", "periodo_fim": "2025-06-30"}).json()
    for tipo, qtd in (("REMOCAO", "30"), ("EMISSAO", "5")):
        r = client.post(f"/api/monitoramentos/{m['id_monitoramento']}/registros", headers=v["headers"],
                        json={"tipo": tipo, "quantidade_tco2e": qtd, "data_registro": "2025-03-01"})
        assert r.status_code == 201, r.text
    assert client.post(f"/api/monitoramentos/{m['id_monitoramento']}/concluir", headers=v["headers"]).status_code == 200
    pend = client.get("/api/monitoramentos/para-certificar", headers=cert["headers"]).json()
    assert [x["id_monitoramento"] for x in pend] == [m["id_monitoramento"]]
    r = client.post(f"/api/monitoramentos/{m['id_monitoramento']}/decisao", headers=cert["headers"], json={"aprovado": True})
    assert r.status_code == 200, r.text
    assert Decimal(r.json()["credito"]["quantidade_tco2e"]) == Decimal("25")
    assert r.json()["credito"]["origem_emissao"] == "MONITORAMENTO"


def test_transferencia_auditada(client, cenario, fabrica):
    destino = fabrica.empresa()
    t = client.post("/api/transacoes/transferencias", headers=cenario["vendedor"]["headers"], json={
        "id_credito": cenario["credito"]["id_credito"], "id_empresa_destino": destino, "quantidade": "15"})
    assert t.status_code == 201, t.text
    assert auditar(client, cenario, t.json()["id_transacao"]).json()["status"] == "CONCLUIDA"
    assert _saldo(client, cenario["vendedor"], cenario["credito"]["id_credito"]) == Decimal("85")


def test_transferencia_reduz_anuncio_acima_do_saldo(client, cenario, fabrica):
    t = client.post("/api/transacoes/transferencias", headers=cenario["vendedor"]["headers"], json={
        "id_credito": cenario["credito"]["id_credito"], "id_empresa_destino": fabrica.empresa(), "quantidade": "70"})
    assert auditar(client, cenario, t.json()["id_transacao"]).json()["status"] == "CONCLUIDA"
    oferta = client.get("/api/ofertas/minhas", headers=cenario["vendedor"]["headers"]).json()[0]
    assert Decimal(oferta["quantidade_restante"]) == Decimal("30")
    assert comprar(client, cenario, "31").status_code == 400


def test_certificadora_inativa_nao_avalia(client, fabrica):
    v, cert = fabrica.usuario("VENDEDOR"), fabrica.usuario("CERTIFICADORA")
    p = client.post("/api/projetos", headers=v["headers"], json={
        "nome": "Projeto Y", "id_certificadora": cert["id_certificadora"], "metodologias": [fabrica.metodologia()]}).json()
    assert client.post(f"/api/projetos/{p['id_projeto']}/enviar", headers=v["headers"]).status_code == 200
    executar("UPDATE certificadora SET status = 'INATIVA' WHERE id_certificadora = %s", cert["id_certificadora"])
    r = client.post(f"/api/projetos/{p['id_projeto']}/certificacao", headers=cert["headers"],
                    json={"aprovado": True, "parecer": "Ok", "quantidade_creditos": "10"})
    assert r.status_code == 403


def test_empresa_pendente_nao_cadastra_projeto(client, fabrica):
    v = fabrica.usuario("VENDEDOR", id_empresa=fabrica.empresa("PENDENTE"))
    r = client.post("/api/projetos", headers=v["headers"], json={"nome": "Projeto X"})
    assert r.status_code == 400 and r.json()["codigo"] == "EMPRESA_INATIVA"


def test_dashboard_e_relatorio(client, cenario):
    t = comprar(client, cenario).json()
    auditar(client, cenario, t["id_transacao"])
    d = client.get("/api/dashboard", headers=cenario["comprador"]["headers"]).json()
    assert d["projetos"]["aprovados"] == 1
    assert Decimal(d["creditos"]["emitidos"]["tco2e"]) == Decimal("100")
    assert Decimal(d["creditos"]["comercializados"]["tco2e"]) == Decimal("10")
    assert Decimal(d["transacoes"]["valor_total"]) == Decimal("500")
    csv = client.get("/api/relatorios/co2.csv", headers=cenario["comprador"]["headers"])
    assert csv.status_code == 200 and "emitido_tco2e" in csv.text
