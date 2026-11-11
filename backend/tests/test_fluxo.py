from decimal import Decimal


def test_fluxo_completo(client, cenario):
    comprador, vendedor, auditor = cenario["comprador"], cenario["vendedor"], cenario["auditor"]
    cid = cenario["credito"]["id"]

    credito = client.get(f"/api/creditos/{cid}", headers=comprador["headers"]).json()
    assert credito["status"] == "VALIDADO" and credito["a_venda"] is True
    assert credito["codigo_serial"].startswith("CT-")
    assert len(credito["hash_registro"]) == 64

    validacao = client.get(f"/api/creditos/{cid}/validacao", headers=comprador["headers"]).json()
    assert validacao["resultado"] == "APROVADO" and validacao["auditor"]["id"] == auditor["id"]

    mercado = client.get("/api/creditos", headers=comprador["headers"], params={"a_venda": True}).json()
    assert [c["id"] for c in mercado] == [cid]

    r = client.post("/api/transacoes", headers=comprador["headers"], json={"credito_id": cid})
    assert r.status_code == 201, r.text
    t = r.json()
    assert Decimal(t["valor_total"]) == Decimal("5000.00")
    assert t["vendedor"]["id"] == vendedor["id"] and t["comprador"]["id"] == comprador["id"]

    credito = client.get(f"/api/creditos/{cid}", headers=comprador["headers"]).json()
    assert credito["status"] == "VENDIDO" and credito["a_venda"] is False
    assert credito["proprietario"]["id"] == comprador["id"]

    assert len(client.get("/api/transacoes", headers=vendedor["headers"]).json()) == 1
    assert len(client.get("/api/creditos", headers=comprador["headers"], params={"meus": True}).json()) == 1

    rel = client.get("/api/relatorios/co2", headers=vendedor["headers"]).json()
    assert Decimal(rel["total_toneladas_evitadas"]) == Decimal("100")
    assert Decimal(rel["total_toneladas_vendidas"]) == Decimal("100")
    assert rel["por_projeto"][0]["projeto"] == "Reflorestamento Mata Atlântica"
    assert Decimal(rel["por_tipo"]["REFLORESTAMENTO"]) == Decimal("100")

    dash = client.get("/api/dashboard", headers=auditor["headers"]).json()
    assert dash["total_projetos"] == 1 and dash["total_transacoes"] == 1
    assert Decimal(dash["volume_financeiro"]) == Decimal("5000")
    assert dash["creditos_por_status"]["VENDIDO"] == 1
    assert dash["transacoes_por_mes"][0]["quantidade"] == 1


def test_credito_pendente_ou_rejeitado_nao_entra_no_relatorio(client, cenario):
    v, a = cenario["vendedor"], cenario["auditor"]
    pid = cenario["projeto"]["id"]
    pendente = client.post("/api/creditos", headers=v["headers"], json={"projeto_id": pid, "ano_referencia": 2024, "toneladas_co2": "30"}).json()
    rejeitado = client.post("/api/creditos", headers=v["headers"], json={"projeto_id": pid, "ano_referencia": 2024, "toneladas_co2": "40"}).json()
    client.post(f"/api/creditos/{rejeitado['id']}/validar", headers=a["headers"], json={"resultado": "REJEITADO", "parecer": "Sem evidências"})

    rel = client.get("/api/relatorios/co2", headers=v["headers"]).json()
    assert Decimal(rel["total_toneladas_evitadas"]) == Decimal("100")
    assert client.get(f"/api/creditos/{pendente['id']}", headers=v["headers"]).json()["status"] == "PENDENTE"
    filtrado = client.get("/api/relatorios/co2", headers=v["headers"], params={"ano_inicio": 2025, "ano_fim": 2025}).json()
    assert [l["ano"] for l in filtrado["por_ano"]] == [2025]


def test_credito_so_e_validado_uma_vez(client, cenario):
    r = client.post(f"/api/creditos/{cenario['credito']['id']}/validar", headers=cenario["auditor"]["headers"],
                    json={"resultado": "REJEITADO"})
    assert r.status_code == 409


def test_credito_rejeitado_nao_pode_ser_ofertado(client, cenario):
    v, a = cenario["vendedor"], cenario["auditor"]
    c = client.post("/api/creditos", headers=v["headers"], json={"projeto_id": cenario["projeto"]["id"], "ano_referencia": 2024, "toneladas_co2": "1"}).json()
    client.post(f"/api/creditos/{c['id']}/validar", headers=a["headers"], json={"resultado": "REJEITADO"})
    assert client.post(f"/api/creditos/{c['id']}/oferta", headers=v["headers"], json={"preco_tonelada": "10"}).status_code == 409


def test_projeto_inativo_nao_gera_creditos(client, cenario):
    v = cenario["vendedor"]
    pid = cenario["projeto"]["id"]
    assert client.delete(f"/api/projetos/{pid}", headers=v["headers"]).status_code == 204
    assert client.get(f"/api/projetos/{pid}", headers=v["headers"]).json()["status"] == "INATIVO"
    r = client.post("/api/creditos", headers=v["headers"], json={"projeto_id": pid, "ano_referencia": 2025, "toneladas_co2": "1"})
    assert r.status_code == 400


def test_retirar_oferta(client, cenario):
    v, c = cenario["vendedor"], cenario["comprador"]
    cid = cenario["credito"]["id"]
    assert client.delete(f"/api/creditos/{cid}/oferta", headers=v["headers"]).json()["a_venda"] is False
    assert client.post("/api/transacoes", headers=c["headers"], json={"credito_id": cid}).status_code == 409


def test_admin_gerencia_usuarios(client):
    token = client.post("/api/auth/login", json={"email": "admin@carbontrace.com", "senha": "Admin@12345"}).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r = client.post("/api/usuarios", headers=h, json={"nome": "Auditora", "email": "aud@t.com", "senha": "Senha@123", "perfil": "AUDITOR"})
    assert r.status_code == 201 and r.json()["perfil"] == "AUDITOR"
    assert len(client.get("/api/usuarios", headers=h, params={"perfil": "AUDITOR"}).json()) == 1
    me = client.get("/api/auth/me", headers=h).json()
    assert client.patch(f"/api/usuarios/{me['id']}", headers=h, json={"ativo": False}).status_code == 400
