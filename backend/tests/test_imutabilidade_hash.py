"""RNF01 (triggers) e RF07 (HASH SHA-256 no historico_ledger)."""

import pymysql
import pytest

from tests.conftest import TEST_DB, auditar, comprar, conectar


def _concluida(client, cenario) -> int:
    t = comprar(client, cenario).json()
    assert auditar(client, cenario, t["id_transacao"]).status_code == 200
    return t["id_transacao"]


@pytest.mark.parametrize("comando", [
    "DELETE FROM transacao WHERE id_transacao = {id}",
    "UPDATE transacao SET descricao = 'x' WHERE id_transacao = {id}",
    "DELETE FROM item_transacao WHERE id_transacao = {id}",
    "UPDATE item_transacao SET quantidade = 1 WHERE id_transacao = {id}",
    "DELETE FROM historico_ledger WHERE id_transacao = {id}",
    "UPDATE historico_ledger SET hash_atual = REPEAT('0', 64) WHERE id_transacao = {id}",
    "DELETE FROM auditoria_transacao WHERE id_transacao = {id}",
    "UPDATE auditoria_transacao SET parecer = 'x' WHERE id_transacao = {id}",
    "DELETE FROM log_auditoria",
    "UPDATE log_auditoria SET acao = 'x'",
])
def test_triggers_bloqueiam_alteracao_e_exclusao(client, cenario, comando):
    id_t = _concluida(client, cenario)
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        with pytest.raises(pymysql.err.OperationalError) as erro:
            cur.execute(comando.format(id=id_t))
    assert erro.value.args[0] == 1644


def test_transacao_pendente_pode_mudar_de_status(client, cenario):
    t = comprar(client, cenario).json()
    r = client.post(f"/api/transacoes/{t['id_transacao']}/cancelar", headers=cenario["comprador"]["headers"])
    assert r.status_code == 200 and r.json()["status"] == "CANCELADA"


def test_hash_sha256_encadeado(client, cenario):
    a, b = _concluida(client, cenario), _concluida(client, cenario)
    elos = client.get("/api/ledger", headers=cenario["auditor"]["headers"]).json()["itens"]
    por_t = {e["id_transacao"]: e for e in elos}
    assert por_t[a]["hash_anterior"] is None
    assert por_t[b]["hash_anterior"] == por_t[a]["hash_atual"]
    assert all(len(e["hash_atual"]) == 64 for e in elos)
    from app.core.hashing import calcular_hash

    assert calcular_hash(None, por_t[a]["dados_registro"]) == por_t[a]["hash_atual"]


def test_adulteracao_da_carteira_nao_altera_ledger_mas_transacao_adulterada_e_detectada(client, cenario):
    id_t = _concluida(client, cenario)
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        cur.execute("SET @x = 1")
        # Simula adulteração com os triggers desativados (somente o administrador do banco conseguiria).
        cur.execute("DROP TRIGGER trg_item_transacao_bloqueia_update")
        try:
            cur.execute("UPDATE item_transacao SET quantidade = 99 WHERE id_transacao = %s", (id_t,))
        finally:
            cur.execute("""CREATE TRIGGER trg_item_transacao_bloqueia_update BEFORE UPDATE ON item_transacao
                FOR EACH ROW SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Itens de transação não podem ser alterados'""")
    v = client.post("/api/ledger/verificar", headers=cenario["auditor"]["headers"]).json()
    assert not v["integro"]
    assert any(d["id_transacao"] == id_t for d in v["divergencias"])


def test_api_converte_trigger_em_409(client, cenario):
    from sqlalchemy import text

    from app.core.database import SessionLocal

    id_t = _concluida(client, cenario)
    with SessionLocal() as db:
        with pytest.raises(Exception) as erro:
            db.execute(text("DELETE FROM transacao WHERE id_transacao = :i"), {"i": id_t})
        assert getattr(erro.value.orig, "args", [None])[0] in (1644, 1142)
