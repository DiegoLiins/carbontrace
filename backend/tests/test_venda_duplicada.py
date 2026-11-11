"""RF06 — Um crédito não pode ser vendido mais de uma vez (aplicação + banco)."""

from concurrent.futures import ThreadPoolExecutor

import pymysql
import pytest
from fastapi.testclient import TestClient


def test_segunda_compra_e_bloqueada(client, criar_usuario, cenario):
    cid = cenario["credito"]["id"]
    assert client.post("/api/transacoes", headers=cenario["comprador"]["headers"], json={"credito_id": cid}).status_code == 201
    outro = criar_usuario("COMPRADOR")
    r = client.post("/api/transacoes", headers=outro["headers"], json={"credito_id": cid})
    assert r.status_code == 409 and "mais de uma vez" in r.json()["detail"]


def test_comprador_nao_pode_revender_credito_vendido(client, cenario):
    cid = cenario["credito"]["id"]
    client.post("/api/transacoes", headers=cenario["comprador"]["headers"], json={"credito_id": cid})
    r = client.post(f"/api/creditos/{cid}/oferta", headers=cenario["comprador"]["headers"], json={"preco_tonelada": "99"})
    assert r.status_code == 403


def test_compras_concorrentes_apenas_uma_sucede(client, criar_usuario, cenario):
    from app.main import app

    cid = cenario["credito"]["id"]
    compradores = [criar_usuario("COMPRADOR") for _ in range(6)]

    def comprar(u):
        with TestClient(app) as c:
            return c.post("/api/transacoes", headers=u["headers"], json={"credito_id": cid}).status_code

    with ThreadPoolExecutor(max_workers=6) as ex:
        resultados = list(ex.map(comprar, compradores))
    assert resultados.count(201) == 1
    assert resultados.count(409) == 5


def test_banco_rejeita_transacao_duplicada_diretamente(client, cenario, sql):
    cid = cenario["credito"]["id"]
    client.post("/api/transacoes", headers=cenario["comprador"]["headers"], json={"credito_id": cid})
    with sql.cursor() as cur, pytest.raises(pymysql.err.IntegrityError):
        cur.execute(
            "INSERT INTO transacoes (codigo, credito_id, vendedor_id, comprador_id, toneladas_co2, preco_tonelada,"
            " valor_total, hash_registro, criado_em) VALUES ('TX-DUP', %s, %s, %s, 1, 1, 1, REPEAT('a',64), NOW())",
            (cid, cenario["vendedor"]["id"], cenario["auditor"]["id"]),
        )
