"""Prompt 11 — Auditoria de integridade por HASH: cadeia íntegra, somente leitura e adulterações controladas."""

import json

import pytest

from app import auditoria_hash
from app.core.hashing import calcular_hash
from tests.conftest import TEST_DB, auditar, comprar, conectar, executar

TRIGGERS = {
    "trg_ledger_bloqueia_update": "BEFORE UPDATE ON historico_ledger FOR EACH ROW "
                                  "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'O histórico do ledger não pode ser alterado'",
    "trg_ledger_bloqueia_delete": "BEFORE DELETE ON historico_ledger FOR EACH ROW "
                                  "SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'O histórico do ledger não pode ser apagado'",
}


def adulterar(sql: str, *args):
    """Simula alguém com acesso de administrador ao MySQL desligando os triggers. Só nos testes."""
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        for nome in TRIGGERS:
            cur.execute(f"DROP TRIGGER IF EXISTS {nome}")
        try:
            cur.execute(sql, args)
        finally:
            for nome, corpo in TRIGGERS.items():
                cur.execute(f"CREATE TRIGGER {nome} {corpo}")


def linhas(sql: str, *args):
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchall()


@pytest.fixture
def cadeia(client, cenario):
    """Três compras concluídas (dados fictícios): três registros encadeados no ledger."""
    ids = []
    for _ in range(3):
        t = comprar(client, cenario, "5").json()
        assert auditar(client, cenario, t["id_transacao"]).status_code == 200
        ids.append(t["id_transacao"])
    elos = [r[0] for r in linhas("SELECT id_historico FROM historico_ledger ORDER BY id_historico")]
    return {"transacoes": ids, "elos": elos}


def verificar(client, cenario) -> dict:
    r = client.post("/api/ledger/verificar", headers=cenario["auditor"]["headers"])
    assert r.status_code == 200, r.text
    return r.json()


def achados(relatorio: dict, cadeia: dict) -> set:
    pos_elo = {e: i for i, e in enumerate(cadeia["elos"])}
    pos_t = {t: f"t{i}" for i, t in enumerate(cadeia["transacoes"])}
    return {(pos_elo.get(d["id_historico"]) if d["id_historico"] else pos_t[d["id_transacao"]], d["codigo"])
            for d in relatorio["divergencias"]}


def test_cadeia_integra_com_dados_de_demonstracao(client, cenario, cadeia):
    r = verificar(client, cenario)
    assert r["integro"] and r["divergencias"] == [] and r["primeira_quebra"] is None
    assert r["total_registros"] == r["registros_integros"] == r["transacoes_concluidas"] == 3
    assert r["algoritmo"].startswith("SHA-256")
    primeiro, segundo = r["eventos"][0], r["eventos"][1]
    assert primeiro["hash_anterior"] is None and segundo["hash_anterior"] == primeiro["hash_atual"]
    assert primeiro["tipo"] == "COMPRA_VENDA" and primeiro["id_transacao"] == cadeia["transacoes"][0]
    assert primeiro["id_usuario"] == cenario["comprador"]["id"] and primeiro["id_auditor"] == cenario["auditor"]["id"]
    assert primeiro["data_transacao"] and primeiro["registrado_em"] and primeiro["codigos"] == []
    historico = client.get("/api/ledger/auditorias", headers=cenario["auditor"]["headers"]).json()
    assert historico[0]["id_log"] == r["id_log"] and historico[0]["detalhes"]["integro"] is True
    assert historico[0]["usuario"]["id_usuario"] == cenario["auditor"]["id"]


def test_verificacao_somente_le_os_registros_historicos(client, cenario, cadeia):
    tabelas = "historico_ledger, transacao, item_transacao, auditoria_transacao"
    antes = linhas(f"CHECKSUM TABLE {tabelas}")
    logs = linhas("SELECT COUNT(*) FROM log_auditoria")[0][0]
    verificar(client, cenario)
    assert linhas(f"CHECKSUM TABLE {tabelas}") == antes
    novos = linhas("SELECT acao FROM log_auditoria ORDER BY id_log DESC LIMIT %s",
                   linhas("SELECT COUNT(*) FROM log_auditoria")[0][0] - logs)
    assert [n[0] for n in novos] == ["VERIFICAR_LEDGER"]


CASOS = {
    "dados_registro": ("UPDATE historico_ledger SET dados_registro = JSON_SET(dados_registro, '$.id_empresa_destino', 999999) "
                       "WHERE id_historico = %s", 1, {(1, "HASH_DIVERGENTE"), (1, "DADOS_DIVERGENTES")}),
    "hash_atual": ("UPDATE historico_ledger SET hash_atual = SHA2('adulterado', 256) WHERE id_historico = %s", 1,
                   {(1, "HASH_DIVERGENTE"), (2, "ENCADEAMENTO_QUEBRADO")}),
    "hash_anterior": ("UPDATE historico_ledger SET hash_anterior = SHA2('outro', 256) WHERE id_historico = %s", 1,
                      {(1, "ENCADEAMENTO_QUEBRADO"), (1, "HASH_DIVERGENTE")}),
    "inicio_da_cadeia": ("UPDATE historico_ledger SET hash_anterior = REPEAT('a', 64) WHERE id_historico = %s", 0,
                         {(0, "INICIO_DA_CADEIA"), (0, "HASH_DIVERGENTE")}),
    "formato": ("UPDATE historico_ledger SET hash_atual = UPPER(hash_atual) WHERE id_historico = %s", 1,
                {(1, "FORMATO_HASH"), (1, "HASH_DIVERGENTE"), (2, "ENCADEAMENTO_QUEBRADO")}),
    "metadados_invalidos": ("UPDATE historico_ledger SET dados_registro = JSON_SET(dados_registro, '$.id_usuario', 'abc', "
                            "'$.tipo', 99) WHERE id_historico = %s", 1, {(1, "HASH_DIVERGENTE"), (1, "DADOS_DIVERGENTES")}),
    "data": ("UPDATE historico_ledger SET registrado_em = registrado_em + INTERVAL 1 DAY WHERE id_historico = %s", 1,
             {(1, "DATA_DIVERGENTE"), (2, "DATA_FORA_DE_ORDEM")}),
    "registro_apagado": ("DELETE FROM historico_ledger WHERE id_historico = %s", 1,
                         {(2, "ENCADEAMENTO_QUEBRADO"), ("t1", "TRANSACAO_SEM_REGISTRO")}),
}


@pytest.mark.parametrize("caso", CASOS)
def test_alteracao_indevida_e_detectada(client, cenario, cadeia, caso):
    sql, posicao, esperado = CASOS[caso]
    adulterar(sql, cadeia["elos"][posicao])
    r = verificar(client, cenario)
    assert not r["integro"]
    assert achados(r, cadeia) == esperado
    assert r["primeira_quebra"] == cadeia["elos"][min(p for p, _ in esperado if isinstance(p, int))]
    assert r["registros_integros"] == 3 - len({p for p, _ in esperado if isinstance(p, int)}) - (caso == "registro_apagado")
    detalhes = client.get("/api/ledger/auditorias", headers=cenario["auditor"]["headers"]).json()[0]["detalhes"]
    assert detalhes["integro"] is False and detalhes["registros_envolvidos"]


def test_referencia_trocada_e_detectada(client, cenario, cadeia):
    adulterar("UPDATE historico_ledger SET id_transacao = %s WHERE id_historico = %s", cadeia["transacoes"][0], cadeia["elos"][1])
    r = verificar(client, cenario)
    assert achados(r, cadeia) == {(1, "REFERENCIA_DIVERGENTE"), (1, "DADOS_DIVERGENTES"), (1, "REGISTRO_DUPLICADO"),
                                  ("t1", "TRANSACAO_SEM_REGISTRO")}


def test_registro_falso_com_hash_valido_e_detectado(client, cenario, cadeia):
    """Mesmo com HASH recalculado corretamente, um registro forjado repete uma transação já registrada."""
    dados, ultimo = linhas("SELECT dados_registro FROM historico_ledger WHERE id_historico = %s", cadeia["elos"][0])[0][0], \
        linhas("SELECT hash_atual FROM historico_ledger ORDER BY id_historico DESC LIMIT 1")[0][0]
    dados = json.loads(dados)
    forjado = executar("INSERT INTO historico_ledger (id_transacao, hash_anterior, hash_atual, dados_registro, registrado_em) "
                       "VALUES (%s, %s, %s, %s, (SELECT data_auditoria FROM auditoria_transacao WHERE id_transacao = %s "
                       "AND resultado = 'APROVADA'))", cadeia["transacoes"][0], ultimo, calcular_hash(ultimo, dados),
                       json.dumps(dados), cadeia["transacoes"][0])
    r = verificar(client, cenario)
    # A data copiada da transação antiga pode também ficar fora de ordem (depende do segundo em que os elos foram gravados).
    achados = {(d["id_historico"], d["codigo"]) for d in r["divergencias"]}
    assert (forjado, "REGISTRO_DUPLICADO") in achados
    assert achados <= {(forjado, "REGISTRO_DUPLICADO"), (forjado, "DATA_FORA_DE_ORDEM")}


def test_verificacao_de_uma_transacao_aponta_o_problema(client, cenario, cadeia):
    adulterar("UPDATE historico_ledger SET hash_atual = SHA2('x', 256) WHERE id_historico = %s", cadeia["elos"][1])
    r = client.get(f"/api/ledger/transacoes/{cadeia['transacoes'][1]}", headers=cenario["auditor"]["headers"]).json()
    assert not r["integro"] and r["codigos"] == ["HASH_DIVERGENTE"]
    r = client.get(f"/api/ledger/transacoes/{cadeia['transacoes'][2]}", headers=cenario["auditor"]["headers"]).json()
    assert r["codigos"] == ["ENCADEAMENTO_QUEBRADO"]


def test_rotina_por_linha_de_comando(client, cenario, cadeia, capsys):
    assert auditoria_hash.main([]) == 0
    assert "CADEIA ÍNTEGRA" in capsys.readouterr().out
    logs = linhas("SELECT COUNT(*) FROM log_auditoria WHERE acao = 'VERIFICAR_LEDGER'")[0][0]
    assert logs == 0
    adulterar(CASOS["dados_registro"][0], cadeia["elos"][1])
    assert auditoria_hash.main(["--json", "--registrar"]) == 1
    relatorio = json.loads(capsys.readouterr().out)
    assert relatorio["primeira_quebra"] == cadeia["elos"][1] and relatorio["resumo"] == {"HASH_DIVERGENTE": 1, "DADOS_DIVERGENTES": 1}
    assert linhas("SELECT id_usuario FROM log_auditoria WHERE acao = 'VERIFICAR_LEDGER'") == ((None,),)
