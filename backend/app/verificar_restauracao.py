"""Validação da aplicação depois de restaurar um backup do MySQL. Somente leitura.

Uso:  python -m app.verificar_restauracao [--json]
Confere conexão, estrutura (tabelas, triggers, privilégios), cadeia de HASH e consistência dos saldos.
Código de saída: 0 = tudo certo, 1 = problemas encontrados, 2 = erro ao executar.
"""

import argparse
import json
import sys

from sqlalchemy import text

from app.core.database import SessionLocal, verificar_conexao
from app.services import ledger, saude

CONSISTENCIA = {
    "CARTEIRA_ACIMA_DO_EMITIDO": (
        "Soma das carteiras maior que o total emitido do crédito",
        "SELECT c.id_credito FROM credito c JOIN carteira_credito cc ON cc.id_credito = c.id_credito "
        "GROUP BY c.id_credito, c.quantidade_tco2e "
        "HAVING SUM(cc.quantidade_disponivel + cc.quantidade_bloqueada) > c.quantidade_tco2e"),
    "ANUNCIO_ACIMA_DO_SALDO": (
        "Anúncios ativos somam mais que o saldo disponível da empresa",
        "SELECT o.id_empresa, o.id_credito FROM oferta o JOIN carteira_credito cc "
        "ON cc.id_empresa = o.id_empresa AND cc.id_credito = o.id_credito WHERE o.status = 'ATIVA' "
        "GROUP BY o.id_empresa, o.id_credito, cc.quantidade_disponivel HAVING SUM(o.quantidade_restante) > cc.quantidade_disponivel"),
    "TRANSACAO_SEM_ITEM": (
        "Transação sem item",
        "SELECT t.id_transacao FROM transacao t LEFT JOIN item_transacao i ON i.id_transacao = t.id_transacao "
        "WHERE i.id_transacao IS NULL"),
    "CONCLUIDA_SEM_APROVACAO": (
        "Transação concluída sem aprovação do Auditor",
        "SELECT t.id_transacao FROM transacao t WHERE t.status = 'CONCLUIDA' AND NOT EXISTS "
        "(SELECT 1 FROM auditoria_transacao a WHERE a.id_transacao = t.id_transacao AND a.resultado = 'APROVADA')"),
}


def verificar() -> dict:
    conectado, latencia = verificar_conexao()
    if not conectado:
        return {"ok": False, "etapas": [{"etapa": "conexao", "ok": False, "detalhe": "Banco indisponível"}]}
    etapas = [{"etapa": "conexao", "ok": True, "detalhe": f"{latencia} ms"}]
    with SessionLocal() as db:
        d = saude.diagnostico(db)
        problemas = d["tabelas_faltando"] + d["triggers_faltando"] + d["privilegios_faltando"] + d["alertas"]
        etapas.append({"etapa": "estrutura", "ok": not problemas, "detalhe": problemas or
                       f"tabelas ok; triggers {'ok' if d['triggers_verificados'] else 'não visíveis ao usuário'}; privilégios ok"})
        h = ledger.auditar(db)
        etapas.append({"etapa": "hash", "ok": h["integro"],
                       "detalhe": f"{h['registros_integros']}/{h['total_registros']} registros íntegros"
                       + ("" if h["integro"] else f"; {h['resumo']}; primeiro problema #{h['primeira_quebra']}")})
        for codigo, (descricao, sql) in CONSISTENCIA.items():
            linhas = [list(r) for r in db.execute(text(sql)).all()]
            etapas.append({"etapa": codigo, "ok": not linhas, "detalhe": descricao if not linhas else
                           f"{descricao}: {linhas[:20]}"})
    return {"ok": all(e["ok"] for e in etapas), "etapas": etapas}


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--json", action="store_true")
    opcoes = args.parse_args(argv)
    try:
        r = verificar()
    except Exception as erro:  # noqa: BLE001
        print(f"Falha ao executar a validação: {erro.__class__.__name__}", file=sys.stderr)
        return 2
    if opcoes.json:
        print(json.dumps(r, ensure_ascii=False, default=str, indent=2))
    else:
        for e in r["etapas"]:
            print(f"[{'OK' if e['ok'] else 'PROBLEMA'}] {e['etapa']}: {e['detalhe']}")
        print("Resultado:", "APLICAÇÃO VALIDADA" if r["ok"] else "PROBLEMAS ENCONTRADOS")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
