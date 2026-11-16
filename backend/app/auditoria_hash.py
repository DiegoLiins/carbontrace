"""Rotina de auditoria de integridade do historico_ledger, fora do site.

Uso:  python -m app.auditoria_hash [--json] [--registrar]
Somente lê o banco. Com --registrar, grava o resultado no log_auditoria (sem usuário, como rotina do sistema).
Código de saída: 0 = cadeia íntegra, 1 = inconsistências encontradas, 2 = erro na execução.
"""

import argparse
import json
import sys

from app.core.database import SessionLocal
from app.services import ledger


def _texto(r: dict) -> str:
    linhas = [
        "Auditoria de integridade do historico_ledger (cadeia de hashes; não é uma blockchain distribuída)",
        f"Executada em: {r['executado_em']:%Y-%m-%d %H:%M:%S} UTC",
        f"Algoritmo: {r['algoritmo']}",
        f"Registros: {r['total_registros']} ({r['registros_integros']} íntegros) · transações concluídas: {r['transacoes_concluidas']}",
        f"Resultado: {'CADEIA ÍNTEGRA' if r['integro'] else 'INCONSISTÊNCIAS ENCONTRADAS'}",
    ]
    if not r["integro"]:
        if r["primeira_quebra"]:
            linhas.append(f"Primeiro registro com problema: #{r['primeira_quebra']}")
        for d in r["divergencias"]:
            elo = f"registro #{d['id_historico']}" if d["id_historico"] else "sem registro"
            extra = f" (esperado {d['esperado']}, encontrado {d['encontrado']})" if d["esperado"] or d["encontrado"] else ""
            campos = f" campos: {', '.join(d['campos'])}" if d["campos"] else ""
            linhas.append(f"  [{d['codigo']}] {elo}, transação #{d['id_transacao']}: {d['motivo']}{extra}{campos}")
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--json", action="store_true", help="imprime o relatório completo em JSON")
    args.add_argument("--registrar", action="store_true", help="grava o resultado no log_auditoria")
    opcoes = args.parse_args(argv)
    try:
        with SessionLocal() as db:
            r = ledger.verificar_cadeia(db, None) if opcoes.registrar else ledger.auditar(db)
    except Exception as erro:  # noqa: BLE001
        print(f"Falha ao executar a auditoria: {erro.__class__.__name__}", file=sys.stderr)
        return 2
    print(json.dumps(r, default=str, ensure_ascii=False, indent=2) if opcoes.json else _texto(r))
    return 0 if r["integro"] else 1


if __name__ == "__main__":
    sys.exit(main())
