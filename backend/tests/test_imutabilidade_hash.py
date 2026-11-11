"""RNF01 (triggers de imutabilidade) e RF07 (auditoria de integridade por HASH)."""

import pymysql
import pytest

from tests.conftest import aplicar_schema


@pytest.fixture
def vendido(client, cenario):
    cenario["transacao"] = client.post("/api/transacoes", headers=cenario["comprador"]["headers"],
                                       json={"credito_id": cenario["credito"]["id"]}).json()
    return cenario


@pytest.mark.parametrize("comando", [
    "UPDATE transacoes SET valor_total = 1",
    "DELETE FROM transacoes",
    "UPDATE validacoes SET resultado = 'REJEITADO'",
    "DELETE FROM validacoes",
    "UPDATE creditos SET toneladas_co2 = 999999",
    "UPDATE creditos SET hash_registro = REPEAT('0', 64)",
    "DELETE FROM creditos",
    "UPDATE creditos SET status = 'VALIDADO', a_venda = TRUE",
    "UPDATE registros_hash SET hash_atual = REPEAT('f', 64)",
    "DELETE FROM registros_hash",
])
def test_triggers_bloqueiam_alteracao_de_registros_protegidos(vendido, sql, comando):
    with sql.cursor() as cur, pytest.raises(pymysql.err.OperationalError) as erro:
        cur.execute(comando)
    assert erro.value.args[0] == 1644


def test_auditoria_integra(client, vendido):
    r = client.post("/api/auditoria/hash", headers=vendido["auditor"]["headers"])
    assert r.status_code == 201
    a = r.json()
    assert a["integro"] is True and a["divergencias"] == 0
    assert a["total_registros"] == 3  # crédito, validação e transação
    hist = client.get("/api/auditoria/hash", headers=vendido["auditor"]["headers"]).json()
    assert hist[0]["id"] == a["id"]
    cadeia = client.get("/api/auditoria/cadeia", headers=vendido["auditor"]["headers"]).json()
    assert cadeia[-1]["hash_anterior"] == "0" * 64
    assert cadeia[0]["hash_anterior"] == cadeia[1]["hash_atual"]


def test_verificacao_individual(client, vendido):
    r = client.get(f"/api/auditoria/verificar/TRANSACAO/{vendido['transacao']['id']}", headers=vendido["comprador"]["headers"])
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["integro"] is True and corpo["hash_armazenado"] == corpo["hash_recalculado"]


def test_auditoria_detecta_adulteracao_mesmo_sem_triggers(client, vendido, sql):
    """Simula um DBA mal-intencionado que remove o trigger e altera dados diretamente no banco."""
    try:
        with sql.cursor() as cur:
            cur.execute("DROP TRIGGER trg_transacoes_bloqueia_update")
            cur.execute("UPDATE transacoes SET valor_total = 1.00 WHERE id = %s", (vendido["transacao"]["id"],))
        r = client.post("/api/auditoria/hash", headers=vendido["auditor"]["headers"]).json()
        assert r["integro"] is False
        assert r["divergencias"] >= 1
        assert all(d["entidade"] == "TRANSACAO" for d in r["detalhes"])
        v = client.get(f"/api/auditoria/verificar/TRANSACAO/{vendido['transacao']['id']}",
                       headers=vendido["auditor"]["headers"]).json()
        assert v["integro"] is False and v["hash_armazenado"] != v["hash_recalculado"]
    finally:
        aplicar_schema()


def test_auditoria_detecta_quebra_da_cadeia(client, vendido, sql):
    try:
        with sql.cursor() as cur:
            cur.execute("DROP TRIGGER trg_registros_hash_bloqueia_delete")
            cur.execute("DELETE FROM registros_hash ORDER BY id LIMIT 1")
        r = client.post("/api/auditoria/hash", headers=vendido["auditor"]["headers"]).json()
        assert r["integro"] is False
        motivos = " ".join(d["motivo"] for d in r["detalhes"])
        assert "encadeamento" in motivos and "sem elo" in motivos
    finally:
        aplicar_schema()


def test_api_traduz_erro_de_trigger_para_409(client, vendido, sql):
    """Se uma alteração proibida chegar ao banco, o trigger barra e a API responde 409 (não 500)."""
    from sqlalchemy import text

    from app.core.database import SessionLocal
    from app.main import app

    @app.get("/api/_teste_trigger")
    def _forcar():
        with SessionLocal() as db:
            db.execute(text("UPDATE transacoes SET valor_total = 1"))
            db.commit()

    try:
        r = client.get("/api/_teste_trigger")
        assert r.status_code == 409 and "imutavel" in r.json()["detail"]
    finally:
        app.router.routes = [rt for rt in app.router.routes if getattr(rt, "path", "") != "/api/_teste_trigger"]
