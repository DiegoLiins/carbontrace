"""Verificação da conexão com o MySQL: estrutura esperada pela aplicação e privilégios do usuário conectado."""

import re
import time

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import Base, estado_pool

TRIGGERS_ESPERADOS = sorted(
    f"trg_{tabela}_bloqueia_{op}"
    for tabela in ("transacao", "item_transacao", "ledger", "auditoria_transacao", "log_auditoria")
    for op in ("delete", "update")
)
PRIVILEGIOS_NECESSARIOS = {"SELECT", "INSERT", "UPDATE"}
# Única exclusão feita pela aplicação (desvincular metodologia ao editar projeto): exigida e permitida só nesta tabela.
EXCECOES_PERMITIDAS = {("DELETE", "projeto_metodologia")}
_GRANT = re.compile(r"^GRANT (?P<privs>.+?) ON (?P<alvo>\S+) TO ", re.IGNORECASE)


def analisar_privilegios(grants: list[str], banco: str) -> dict:
    no_banco: set[str] = set()
    por_tabela: set[tuple[str, str]] = set()
    pode_ver_triggers = False
    alertas: list[str] = []
    for g in grants:
        m = _GRANT.match(g)
        if not m:
            continue
        privs = {p.strip().upper() for p in m["privs"].split(",")}
        alvo = m["alvo"].replace("`", "")
        if privs & {"TRIGGER", "ALL PRIVILEGES"} and alvo in ("*.*", f"{banco}.*"):
            pode_ver_triggers = True
        if "WITH GRANT OPTION" in g.upper():
            alertas.append(f"GRANT OPTION em {alvo}")
        if alvo == "*.*":
            extras = privs - {"USAGE"}
            if extras:
                alertas.append(f"Privilégios globais: {', '.join(sorted(extras))}")
            continue
        base, _, tabela = alvo.partition(".")
        if base != banco:
            continue
        if tabela == "*":
            no_banco |= privs
            extras = privs - PRIVILEGIOS_NECESSARIOS
        else:
            por_tabela |= {(p, tabela) for p in privs}
            extras = {p for p in privs - PRIVILEGIOS_NECESSARIOS if (p, tabela) not in EXCECOES_PERMITIDAS}
        if extras:
            alertas.append(f"Privilégios além do necessário em {alvo}: {', '.join(sorted(extras))}")
    if "ALL PRIVILEGES" in no_banco:
        faltando = []
    else:
        faltando = sorted(PRIVILEGIOS_NECESSARIOS - no_banco)
        faltando += sorted(f"{p} em {t}" for p, t in EXCECOES_PERMITIDAS if p not in no_banco and (p, t) not in por_tabela)
    return {"privilegios_faltando": faltando, "alertas": alertas, "_pode_ver_triggers": pode_ver_triggers}


def diagnostico(db: Session) -> dict:
    # Usa a conexão da própria sessão para não disputar o pool com a requisição.
    inicio = time.perf_counter()
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return {"conectado": False, "status": "indisponivel"}
    latencia = round((time.perf_counter() - inicio) * 1000, 1)
    info = db.execute(text("SELECT DATABASE(), CURRENT_USER(), VERSION()")).one()
    banco, usuario, versao = info
    tabelas = set(db.execute(text(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = DATABASE()")).scalars())
    triggers = set(db.execute(text(
        "SELECT trigger_name FROM information_schema.triggers WHERE trigger_schema = DATABASE()")).scalars())
    grants = list(db.execute(text("SHOW GRANTS FOR CURRENT_USER()")).scalars())
    tabelas_faltando = sorted(set(Base.metadata.tables) - tabelas)
    privilegios = analisar_privilegios(grants, banco)
    # information_schema.triggers só lista triggers para quem tem o privilégio TRIGGER, que o usuário
    # mínimo da aplicação não tem; nesse caso a conferência fica com o responsável pelo banco.
    triggers_verificados = bool(triggers) or privilegios.pop("_pode_ver_triggers")
    triggers_faltando = sorted(set(TRIGGERS_ESPERADOS) - triggers) if triggers_verificados else []
    ok = not (tabelas_faltando or triggers_faltando or privilegios["privilegios_faltando"] or privilegios["alertas"])
    return {
        "conectado": True,
        "status": "ok" if ok else "atencao",
        "latencia_ms": latencia,
        "banco": banco,
        "usuario": usuario,
        "versao_mysql": versao,
        "pool": estado_pool(),
        "tabelas_faltando": tabelas_faltando,
        "triggers_verificados": triggers_verificados,
        "triggers_faltando": triggers_faltando,
        **privilegios,
    }
