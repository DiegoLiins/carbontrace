"""Cadeia de HASH no historico_ledger e verificação de integridade (RF07)."""

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.database import engine
from app.core.erros import Conflito
from app.core.hashing import calcular_hash, dados_transacao
from app.models import HistoricoLedger, Transacao, Usuario, agora_utc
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


def _motivos(db: Session, elo: HistoricoLedger, anterior_esperado: str | None, checar_encadeamento: bool) -> list[str]:
    motivos = []
    if checar_encadeamento and elo.hash_anterior != anterior_esperado:
        motivos.append("Quebra de encadeamento: hash_anterior não corresponde ao registro anterior")
    if calcular_hash(elo.hash_anterior, elo.dados_registro) != elo.hash_atual:
        motivos.append("dados_registro não correspondem ao hash_atual")
    transacao = db.get(Transacao, elo.id_transacao)
    if transacao is None or dados_transacao(transacao) != elo.dados_registro:
        motivos.append("A transação no banco difere do conteúdo registrado no ledger")
    return motivos


def verificar_cadeia(db: Session, executor: Usuario, ip: str | None = None) -> dict:
    elos = db.execute(select(HistoricoLedger).order_by(HistoricoLedger.id_historico)).scalars().all()
    divergencias, anterior, com_problema = [], None, set()
    for elo in elos:
        for motivo in _motivos(db, elo, anterior, True):
            divergencias.append({"id_historico": elo.id_historico, "id_transacao": elo.id_transacao, "motivo": motivo})
            com_problema.add(elo.id_historico)
        anterior = elo.hash_atual
    registradas = {e.id_transacao for e in elos}
    for (id_t,) in db.execute(select(Transacao.id_transacao).where(Transacao.status == "CONCLUIDA")).all():
        if id_t not in registradas:
            divergencias.append({"id_historico": None, "id_transacao": id_t,
                                 "motivo": "Transação concluída sem registro no ledger"})
    resultado = {
        "integro": not divergencias,
        "total_registros": len(elos),
        "registros_integros": len(elos) - len(com_problema),
        "divergencias": divergencias,
        "executado_em": agora_utc(),
    }
    registrar_log(db, executor, "VERIFICAR_LEDGER", "historico_ledger", None,
                  {"integro": resultado["integro"], "total_registros": len(elos), "divergencias": len(divergencias)}, ip)
    db.commit()
    return resultado


def verificar_transacao(db: Session, id_transacao: int) -> dict:
    elo = db.execute(select(HistoricoLedger).where(HistoricoLedger.id_transacao == id_transacao)).scalar_one_or_none()
    if elo is None:
        return {"id_transacao": id_transacao, "registrado": False, "integro": False, "hash_atual": None,
                "motivos": ["Transação sem registro no ledger"]}
    anterior = db.execute(
        select(HistoricoLedger.hash_atual).where(HistoricoLedger.id_historico < elo.id_historico)
        .order_by(HistoricoLedger.id_historico.desc()).limit(1)
    ).scalar_one_or_none()
    motivos = _motivos(db, elo, anterior, True)
    return {"id_transacao": id_transacao, "registrado": True, "integro": not motivos, "hash_atual": elo.hash_atual, "motivos": motivos}
