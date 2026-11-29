"""Consultas SQL escritas à mão, independentes do ORM, para conferir os indicadores e relatórios da API.

As mesmas consultas estão em docs/CONFERENCIA_RELATORIOS.md. Situação VALIDADO = não cancelado e com
APROVAR_CREDITO registrado em log_auditoria (regra do Prompt 09).
"""

VALIDADO = ("c.status <> 'CANCELADO' AND EXISTS (SELECT 1 FROM log_auditoria l WHERE l.entidade = 'credito' "
            "AND l.acao = 'APROVAR_CREDITO' AND CAST(l.id_registro_afetado AS UNSIGNED) = c.id_credito)")
COMPRA = "t.status = 'CONCLUIDA' AND t.tipo = 'COMPRA_VENDA'"

INDICADORES = {
    "projetos_total": "SELECT COUNT(*) FROM projeto",
    "projetos_pendentes": "SELECT COUNT(*) FROM projeto WHERE status IN ('EM_ANALISE', 'AGUARDANDO_CERTIFICACAO')",
    "projetos_aprovados": "SELECT COUNT(*) FROM projeto WHERE status = 'APROVADO'",
    "projetos_rejeitados": "SELECT COUNT(*) FROM projeto WHERE status = 'REJEITADO'",
    "creditos_gerados": "SELECT COUNT(*), COALESCE(SUM(quantidade_tco2e), 0) FROM credito",
    "creditos_validados": f"SELECT COUNT(*), COALESCE(SUM(c.quantidade_tco2e), 0) FROM credito c WHERE {VALIDADO}",
    "creditos_disponiveis": "SELECT COUNT(DISTINCT c.id_credito), COALESCE(SUM(cc.quantidade_disponivel), 0) "
                            "FROM credito c JOIN carteira_credito cc ON cc.id_credito = c.id_credito "
                            f"WHERE cc.quantidade_disponivel > 0 AND {VALIDADO}",
    "creditos_comercializados": "SELECT COUNT(DISTINCT i.id_credito), COALESCE(SUM(i.quantidade), 0), "
                                "COALESCE(SUM(i.quantidade * i.preco_unitario), 0) FROM item_transacao i "
                                f"JOIN transacao t ON t.id_transacao = i.id_transacao WHERE {COMPRA}",
    "transacoes_total": "SELECT COUNT(*) FROM transacao",
    "transacoes_concluidas": "SELECT COUNT(*) FROM transacao WHERE status = 'CONCLUIDA'",
}

POR_PROJETO = {
    "gerado": "SELECT COALESCE(SUM(c.quantidade_tco2e), 0) FROM credito c WHERE c.id_projeto = %s "
              "AND c.data_emissao BETWEEN %s AND %s",
    "validado": "SELECT COALESCE(SUM(c.quantidade_tco2e), 0) FROM credito c WHERE c.id_projeto = %s "
                f"AND c.data_emissao BETWEEN %s AND %s AND {VALIDADO}",
    "comercializado": "SELECT COALESCE(SUM(i.quantidade), 0) FROM item_transacao i "
                      "JOIN transacao t ON t.id_transacao = i.id_transacao JOIN credito c ON c.id_credito = i.id_credito "
                      f"WHERE c.id_projeto = %s AND DATE(t.data_transacao) BETWEEN %s AND %s AND {COMPRA}",
    "saldo_monitoramentos": "SELECT COALESCE(SUM(CASE r.tipo WHEN 'EMISSAO' THEN -r.quantidade_tco2e ELSE r.quantidade_tco2e END), 0) "
                            "FROM registro_emissao r JOIN monitoramento m ON m.id_monitoramento = r.id_monitoramento "
                            "WHERE m.id_projeto = %s AND m.status = 'APROVADO' AND r.data_registro BETWEEN %s AND %s",
}


def indicadores_da_api(d: dict) -> dict:
    """Os mesmos indicadores, lidos da resposta de GET /api/dashboard."""
    c, p = d["creditos"], d["projetos"]
    par = lambda x: (x["creditos"], x["tco2e"])  # noqa: E731
    return {
        "projetos_total": (p["total"],), "projetos_pendentes": (p["pendentes"],), "projetos_aprovados": (p["aprovados"],),
        "projetos_rejeitados": (p["rejeitados"],), "creditos_gerados": par(c["gerados"]),
        "creditos_validados": par(c["validados"]), "creditos_disponiveis": par(c["disponiveis"]),
        "creditos_comercializados": (*par(c["comercializados"]), d["transacoes"]["valor_total"]),
        "transacoes_total": (d["transacoes"]["total"],),
        "transacoes_concluidas": (d["transacoes"]["por_status"].get("CONCLUIDA", 0),),
    }
