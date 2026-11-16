"""Cadeia de HASH no historico_ledger e verificação de integridade (RF07)."""

import re
from datetime import timedelta

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.database import engine
from app.core.erros import Conflito
from app.core.hashing import calcular_hash, dados_transacao
from app.models import HistoricoLedger, LogAuditoria, Transacao, Usuario, agora_utc
from app.services.logs import registrar_log

TRAVA = "carbontrace_ledger"


def adquirir_trava():
    """Serializa a escrita no ledger (inclusive com a cadeia vazia).

    GET_LOCK pertence à conexão; por isso usa uma conexão própria, que segura a trava até depois do
    commit da sessão principal (liberar_trava).
    """
    conexao = engine.connect()
    try:
        obtida = conexao.scalar(text("SELECT GET_LOCK(:n, 10)"), {"n": TRAVA})
    except Exception:
        conexao.close()
        raise
    if obtida != 1:
        conexao.close()
        raise Conflito("Ledger ocupado. Tente novamente.", "LEDGER_OCUPADO")
    return conexao


def liberar_trava(conexao) -> None:
    try:
        conexao.scalar(text("SELECT RELEASE_LOCK(:n)"), {"n": TRAVA})
    finally:
        conexao.close()


def registrar(db: Session, transacao: Transacao) -> HistoricoLedger:
    """Acrescenta a transação concluída ao ledger. Chamar com a trava adquirida."""
    ultimo = db.execute(select(HistoricoLedger).order_by(HistoricoLedger.id_historico.desc()).limit(1)).scalar_one_or_none()
    anterior = ultimo.hash_atual if ultimo else None
    dados = dados_transacao(transacao)
    elo = HistoricoLedger(
        id_transacao=transacao.id_transacao,
        hash_anterior=anterior,
        hash_atual=calcular_hash(anterior, dados),
        dados_registro=dados,
        registrado_em=agora_utc(),
    )
    db.add(elo)
    db.flush()
    return elo


ALGORITMO = "SHA-256(hash_anterior ou '' + JSON canônico de dados_registro); chaves ordenadas, sem espaços, UTF-8"
TOLERANCIA_DATA = timedelta(seconds=60)
_HEX64 = re.compile(r"^[0-9a-f]{64}$")

MOTIVOS = {
    "FORMATO_HASH": "HASH fora do formato SHA-256 (64 caracteres hexadecimais minúsculos)",
    "INICIO_DA_CADEIA": "O primeiro registro da cadeia não pode ter hash_anterior",
    "ENCADEAMENTO_QUEBRADO": "Quebra de encadeamento: hash_anterior não corresponde ao registro anterior",
    "HASH_DIVERGENTE": "dados_registro não correspondem ao hash_atual",
    "REFERENCIA_DIVERGENTE": "id_transacao do registro difere do id_transacao protegido pelo HASH",
    "TRANSACAO_NAO_CONCLUIDA": "O registro aponta para uma transação que não está concluída",
    "DADOS_DIVERGENTES": "A transação no banco difere do conteúdo registrado no ledger",
    "REGISTRO_DUPLICADO": "A transação já tem outro registro no ledger",
    "DATA_FORA_DE_ORDEM": "registrado_em anterior ao do registro anterior",
    "DATA_DIVERGENTE": "registrado_em não corresponde à data da aprovação do Auditor",
    "TRANSACAO_SEM_REGISTRO": "Transação concluída sem registro no ledger",
}


def _inconsistencia(codigo: str, elo: HistoricoLedger | None, id_transacao: int | None,
                    esperado=None, encontrado=None, campos: list[str] | None = None) -> dict:
    return {"codigo": codigo, "motivo": MOTIVOS[codigo], "id_historico": elo.id_historico if elo else None,
            "id_transacao": id_transacao, "esperado": None if esperado is None else str(esperado),
            "encontrado": None if encontrado is None else str(encontrado), "campos": campos or []}


def _aprovacao(transacao: Transacao):
    return next((a for a in reversed(transacao.auditorias) if a.resultado == "APROVADA"), None)


def _verificar_elo(db: Session, elo: HistoricoLedger, anterior: HistoricoLedger | None) -> list[dict]:
    """Compara um registro com o anterior da cadeia e com a transação atual. Somente leitura."""
    achados, t_id = [], elo.id_transacao
    for valor in (elo.hash_atual, elo.hash_anterior):
        if valor is not None and not _HEX64.match(valor):
            achados.append(_inconsistencia("FORMATO_HASH", elo, t_id, encontrado=valor))
    if anterior is None:
        if elo.hash_anterior is not None:
            achados.append(_inconsistencia("INICIO_DA_CADEIA", elo, t_id, esperado="NULL", encontrado=elo.hash_anterior))
    else:
        if elo.hash_anterior != anterior.hash_atual:
            achados.append(_inconsistencia("ENCADEAMENTO_QUEBRADO", elo, t_id, anterior.hash_atual, elo.hash_anterior or "NULL"))
        if elo.registrado_em < anterior.registrado_em:
            achados.append(_inconsistencia("DATA_FORA_DE_ORDEM", elo, t_id, f">= {anterior.registrado_em}", elo.registrado_em))
    dados = elo.dados_registro if isinstance(elo.dados_registro, dict) else {}
    calculado = calcular_hash(elo.hash_anterior, dados)
    if calculado != elo.hash_atual:
        achados.append(_inconsistencia("HASH_DIVERGENTE", elo, t_id, calculado, elo.hash_atual))
    if dados.get("id_transacao") != t_id:
        achados.append(_inconsistencia("REFERENCIA_DIVERGENTE", elo, t_id, dados.get("id_transacao"), t_id))
    transacao = db.get(Transacao, t_id)
    if transacao is None or transacao.status != "CONCLUIDA":
        achados.append(_inconsistencia("TRANSACAO_NAO_CONCLUIDA", elo, t_id, "CONCLUIDA",
                                       transacao.status if transacao else "inexistente"))
    if transacao is not None:
        atuais = dados_transacao(transacao)
        if atuais != dados:
            campos = sorted(k for k in set(atuais) | set(dados) if atuais.get(k) != dados.get(k))
            achados.append(_inconsistencia("DADOS_DIVERGENTES", elo, t_id, campos=campos))
        aprovacao = _aprovacao(transacao)
        if aprovacao is not None and abs(elo.registrado_em - aprovacao.data_auditoria) > TOLERANCIA_DATA:
            achados.append(_inconsistencia("DATA_DIVERGENTE", elo, t_id, aprovacao.data_auditoria, elo.registrado_em))
    return achados


def _evento(elo: HistoricoLedger, achados: list[dict]) -> dict:
    """Campos do evento para o relatório. O JSON pode ter sido adulterado: valores de tipo inesperado viram None."""
    dados = elo.dados_registro if isinstance(elo.dados_registro, dict) else {}

    def inteiro(chave):
        v = dados.get(chave)
        return v if isinstance(v, int) and not isinstance(v, bool) else None

    def texto(chave):
        v = dados.get(chave)
        return v if isinstance(v, str) else None

    return {"id_historico": elo.id_historico, "id_transacao": elo.id_transacao, "tipo": texto("tipo"),
            "id_usuario": inteiro("id_usuario"), "id_auditor": inteiro("id_auditor"),
            "data_transacao": texto("data_transacao"), "registrado_em": elo.registrado_em,
            "hash_anterior": elo.hash_anterior, "hash_atual": elo.hash_atual,
            "integro": not achados, "codigos": sorted({a["codigo"] for a in achados})}


def auditar(db: Session) -> dict:
    """Lê a cadeia inteira e devolve o relatório. Não grava nada no banco."""
    elos = db.execute(select(HistoricoLedger).order_by(HistoricoLedger.id_historico)).scalars().all()
    divergencias, eventos, vistos, anterior = [], [], set(), None
    for elo in elos:
        achados = _verificar_elo(db, elo, anterior)
        if elo.id_transacao in vistos:
            achados.append(_inconsistencia("REGISTRO_DUPLICADO", elo, elo.id_transacao))
        vistos.add(elo.id_transacao)
        divergencias += achados
        eventos.append(_evento(elo, achados))
        anterior = elo
    concluidas = db.execute(select(Transacao.id_transacao).where(Transacao.status == "CONCLUIDA")
                            .order_by(Transacao.id_transacao)).scalars().all()
    divergencias += [_inconsistencia("TRANSACAO_SEM_REGISTRO", None, t) for t in concluidas if t not in vistos]
    resumo: dict[str, int] = {}
    for d in divergencias:
        resumo[d["codigo"]] = resumo.get(d["codigo"], 0) + 1
    quebra = next((e["id_historico"] for e in eventos if not e["integro"]), None)
    return {
        "integro": not divergencias,
        "algoritmo": ALGORITMO,
        "total_registros": len(elos),
        "registros_integros": sum(e["integro"] for e in eventos),
        "transacoes_concluidas": len(concluidas),
        "primeira_quebra": quebra,
        "resumo": resumo,
        "divergencias": divergencias,
        "eventos": eventos,
        "executado_em": agora_utc(),
    }


def verificar_cadeia(db: Session, executor: Usuario | None, ip: str | None = None) -> dict:
    """Executa a auditoria e grava o resultado no log_auditoria (o único efeito da verificação)."""
    db.commit()  # snapshot novo: a leitura enxerga todos os registros já confirmados
    resultado = auditar(db)
    log = registrar_log(db, executor, "VERIFICAR_LEDGER", "historico_ledger", None, {
        "integro": resultado["integro"], "total_registros": resultado["total_registros"],
        "registros_integros": resultado["registros_integros"], "primeira_quebra": resultado["primeira_quebra"],
        "resumo": resultado["resumo"], "divergencias": len(resultado["divergencias"]),
        "registros_envolvidos": sorted({d["id_historico"] for d in resultado["divergencias"] if d["id_historico"]})[:200],
        "transacoes_envolvidas": sorted({d["id_transacao"] for d in resultado["divergencias"] if d["id_transacao"]})[:200],
    }, ip)
    db.commit()
    resultado["id_log"] = log.id_log
    return resultado


def historico_auditorias(db: Session, limite: int = 50) -> list[LogAuditoria]:
    return list(db.execute(select(LogAuditoria).where(LogAuditoria.acao == "VERIFICAR_LEDGER")
                           .order_by(LogAuditoria.id_log.desc()).limit(limite)).scalars().all())


def verificar_transacao(db: Session, id_transacao: int) -> dict:
    elos = db.execute(select(HistoricoLedger).where(HistoricoLedger.id_transacao == id_transacao)
                      .order_by(HistoricoLedger.id_historico)).scalars().all()
    if not elos:
        return {"id_transacao": id_transacao, "registrado": False, "integro": False, "hash_atual": None,
                "motivos": [MOTIVOS["TRANSACAO_SEM_REGISTRO"]], "codigos": ["TRANSACAO_SEM_REGISTRO"]}
    elo = elos[0]
    anterior = db.execute(select(HistoricoLedger).where(HistoricoLedger.id_historico < elo.id_historico)
                          .order_by(HistoricoLedger.id_historico.desc()).limit(1)).scalar_one_or_none()
    achados = _verificar_elo(db, elo, anterior)
    achados += [_inconsistencia("REGISTRO_DUPLICADO", e, id_transacao) for e in elos[1:]]
    return {"id_transacao": id_transacao, "registrado": True, "integro": not achados, "hash_atual": elo.hash_atual,
            "motivos": [a["motivo"] for a in achados], "codigos": [a["codigo"] for a in achados]}
