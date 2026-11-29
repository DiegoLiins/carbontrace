"""Prompt 12 — Dashboard e relatórios: cada número da API conferido com SQL direto no banco."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from tests.conftest import TEST_DB, auditar, comprar, conectar, executar
from tests.sql_conferencia import INDICADORES, POR_PROJETO, indicadores_da_api
from tests.test_creditos import _monitoramento

HOJE = date.today()


def sql(consulta: str, *args) -> tuple:
    with conectar(TEST_DB) as conn, conn.cursor() as cur:
        cur.execute(consulta, args)
        return tuple(Decimal(str(v)) for v in cur.fetchone())


def norm(valores) -> tuple:
    return tuple(Decimal(str(v)) for v in valores)


@pytest.fixture
def dados(client, cenario, fabrica):
    """Cenário fictício: 100 tCO₂e validadas, venda de 10, crédito de monitoramento pendente, crédito antigo
    sem decisão, projetos pendente e rejeitado de outra empresa."""
    v, pid = cenario["vendedor"], cenario["projeto"]["id_projeto"]
    t = comprar(client, cenario, "10").json()
    assert auditar(client, cenario, t["id_transacao"]).status_code == 200
    comprar(client, cenario, "5", comprador=fabrica.usuario("COMPRADOR"))
    _, credito_mon = _monitoramento(client, v, cenario["certificadora"], pid, remocao="30", emissao="5")
    executar("INSERT INTO credito (id_projeto, codigo_rastreabilidade, quantidade_tco2e, origem_emissao, data_emissao, status) "
             "VALUES (%s, 'ANTIGO-2025', 7, 'APROVACAO_PROJETO', '2025-01-15', 'DISPONIVEL')", pid)
    outro = fabrica.usuario("VENDEDOR")
    for status in ("EM_ANALISE", "REJEITADO"):
        executar("INSERT INTO projeto (id_empresa, id_usuario_responsavel, nome, status, criado_em) "
                 "VALUES (%s, %s, %s, %s, NOW())", outro["id_empresa"], outro["id"], f"[FICTÍCIO] {status}", status)
    return {"pid": pid, "credito_mon": credito_mon, "outro": outro}


def test_dashboard_confere_com_sql_direto(client, cenario, dados):
    api = indicadores_da_api(client.get("/api/dashboard", headers=cenario["comprador"]["headers"]).json())
    for nome, consulta in INDICADORES.items():
        assert norm(api[nome]) == sql(consulta), nome


def test_valores_esperados_do_cenario(client, cenario, dados):
    d = client.get("/api/dashboard", headers=cenario["comprador"]["headers"]).json()
    assert (d["projetos"]["total"], d["projetos"]["pendentes"], d["projetos"]["aprovados"], d["projetos"]["rejeitados"]) == (3, 1, 1, 1)
    assert Decimal(d["creditos"]["gerados"]["tco2e"]) == Decimal("132")       # 100 + 25 (monitoramento) + 7 (antigo)
    assert Decimal(d["co2_evitado_tco2e"]) == Decimal("100")                  # só o crédito validado
    assert Decimal(d["creditos"]["comercializados"]["tco2e"]) == Decimal("10")  # o pedido pendente de 5 não conta
    assert Decimal(d["creditos"]["disponiveis"]["tco2e"]) == Decimal("100")   # 90 do vendedor + 10 do comprador
    assert Decimal(d["creditos"]["anunciados"]["tco2e"]) == Decimal("50")
    sit = {s["situacao"]: Decimal(s["tco2e"]) for s in d["creditos"]["por_situacao"]}
    assert sit == {"PENDENTE_VALIDACAO": Decimal("32"), "VALIDADO": Decimal("100"), "REPROVADO": 0, "CANCELADO": 0}
    assert d["transacoes"]["total"] == 2 and d["transacoes"]["por_status"] == {"CONCLUIDA": 1, "PENDENTE": 1}


@pytest.mark.parametrize("inicio,fim", [(None, None), ("2025-01-01", "2025-12-31"), (str(HOJE), str(HOJE)),
                                        (str(HOJE - timedelta(days=400)), str(HOJE - timedelta(days=1)))])
def test_relatorio_por_projeto_e_periodo_confere_com_sql(client, cenario, dados, inicio, fim):
    pid, aud = dados["pid"], cenario["auditor"]
    params = {k: v for k, v in {"data_inicio": inicio, "data_fim": fim, "id_projeto": pid}.items() if v}
    r = client.get("/api/relatorios/ambiental", headers=aud["headers"], params=params).json()
    linha = r["por_projeto"][0]
    assert len(r["por_projeto"]) == 1 and linha["id_projeto"] == pid
    a, b = inicio or "1900-01-01", fim or "2999-12-31"
    assert norm([linha["gerado_tco2e"]]) == sql(POR_PROJETO["gerado"], pid, a, b)
    assert norm([linha["validado_tco2e"]]) == sql(POR_PROJETO["validado"], pid, a, b)
    assert norm([linha["comercializado_tco2e"]]) == sql(POR_PROJETO["comercializado"], pid, a, b)
    saldo = sum((Decimal(m["saldo_liquido_tco2e"]) for m in r["monitoramentos"]), Decimal("0"))
    assert norm([saldo]) == sql(POR_PROJETO["saldo_monitoramentos"], pid, a, b)
    assert Decimal(r["totais"]["co2_evitado_tco2e"]) == Decimal(linha["validado_tco2e"])


def test_filtros_de_situacao_origem_e_dimensoes(client, cenario, dados):
    h, pid = cenario["auditor"]["headers"], dados["pid"]
    get = lambda **p: client.get("/api/relatorios/ambiental", headers=h, params=p).json()  # noqa: E731
    assert Decimal(get(situacao="PENDENTE_VALIDACAO", id_projeto=pid)["totais"]["gerado_tco2e"]) == Decimal("32")
    assert Decimal(get(origem="MONITORAMENTO", id_projeto=pid)["totais"]["gerado_tco2e"]) == Decimal("25")
    assert Decimal(get(origem="APROVACAO_PROJETO", id_projeto=pid)["totais"]["gerado_tco2e"]) == Decimal("107")
    assert {p["id_projeto"] for p in get(status_projeto="REJEITADO")["por_projeto"]} == {
        int(x[0]) for x in [sql("SELECT id_projeto FROM projeto WHERE status = 'REJEITADO'")]}
    assert {p["id_empresa"] for p in get(id_empresa=dados["outro"]["id_empresa"])["por_projeto"]} == {dados["outro"]["id_empresa"]}
    tipo = get(id_projeto=pid)["por_projeto"][0]["tipo"]
    por_tipo = get(tipo=tipo)["por_tipo"] if tipo else []
    assert all(t["tipo"] == tipo for t in por_tipo)
    meses = get(id_projeto=pid)["por_mes"]
    assert [m["mes"] for m in meses] == sorted(m["mes"] for m in meses) and "2025-01" in {m["mes"] for m in meses}
    r = get(id_projeto=pid)
    assert r["monitoramentos"][0]["monitoramentos"] == 1
    assert Decimal(r["monitoramentos"][0]["saldo_liquido_tco2e"]) == Decimal("25")
    assert Decimal(r["monitoramentos"][0]["remocao_tco2e"]) == 30 and Decimal(r["monitoramentos"][0]["emissao_tco2e"]) == 5


def test_relatorio_respeita_visibilidade_e_valida_periodo(client, cenario, dados):
    linhas = client.get("/api/relatorios/co2", headers=cenario["comprador"]["headers"]).json()
    assert {p["status"] for p in linhas} <= {"APROVADO", "SUSPENSO"}
    r = client.get("/api/relatorios/ambiental?data_inicio=2026-02-01&data_fim=2026-01-01", headers=cenario["auditor"]["headers"])
    assert r.status_code == 400 and r.json()["codigo"] == "PERIODO_INVALIDO"
    assert client.get("/api/relatorios/ambiental?situacao=XYZ", headers=cenario["auditor"]["headers"]).status_code == 422


def test_csv_usa_os_mesmos_filtros(client, cenario, dados):
    pid = dados["pid"]
    r = client.get(f"/api/relatorios/co2.csv?id_projeto={pid}&data_inicio=2025-01-01&data_fim=2025-12-31",
                   headers=cenario["auditor"]["headers"])
    cabecalho, linha = r.text.strip().splitlines()
    valores = dict(zip(cabecalho.split(";"), linha.split(";")))
    assert valores["id_projeto"] == str(pid) and Decimal(valores["gerado_tco2e"]) == Decimal("7")
    assert Decimal(valores["validado_tco2e"]) == 0 and Decimal(valores["pendente_tco2e"]) == Decimal("7")
