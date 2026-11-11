"""Cadeia de HASH e auditoria de integridade em código (RF07)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.hashing import (
    HASH_GENESIS,
    encadear,
    payload_credito,
    payload_transacao,
    payload_validacao,
    sha256_payload,
)
from app.models import (
    AuditoriaHash,
    Credito,
    RegistroHash,
    Transacao,
    Usuario,
    Validacao,
    agora_utc,
)

ENTIDADES = {
    "CREDITO": (Credito, payload_credito),
    "VALIDACAO": (Validacao, payload_validacao),
    "TRANSACAO": (Transacao, payload_transacao),
}


def registrar_na_cadeia(db: Session, entidade: str, entidade_id: int, hash_registro: str) -> RegistroHash:
    """Acrescenta um elo à cadeia. O último elo é bloqueado (FOR UPDATE) para serializar inserções."""
    ultimo = db.execute(
        select(RegistroHash).order_by(RegistroHash.id.desc()).limit(1).with_for_update()
    ).scalar_one_or_none()
    hash_anterior = ultimo.hash_atual if ultimo else HASH_GENESIS
    elo = RegistroHash(
        entidade=entidade,
        entidade_id=entidade_id,
        hash_registro=hash_registro,
        hash_anterior=hash_anterior,
        hash_atual=encadear(hash_anterior, hash_registro),
        criado_em=agora_utc(),
    )
    db.add(elo)
    db.flush()
    return elo


def verificar_elo(db: Session, elo: RegistroHash, hash_anterior_esperado: str | None) -> tuple[list[str], str]:
    motivos: list[str] = []
    modelo, gerar_payload = ENTIDADES[elo.entidade]
    registro = db.get(modelo, elo.entidade_id)
    recalculado = ""
    if registro is None:
        motivos.append("Registro de origem não encontrado (possível exclusão)")
    else:
        recalculado = sha256_payload(gerar_payload(registro))
        if recalculado != registro.hash_registro:
            motivos.append("Dados do registro não correspondem ao HASH armazenado no registro")
        if recalculado != elo.hash_registro:
            motivos.append("Dados do registro não correspondem ao HASH armazenado na cadeia")
    if hash_anterior_esperado is not None and elo.hash_anterior != hash_anterior_esperado:
        motivos.append("Quebra de encadeamento: hash_anterior não corresponde ao elo anterior")
    if encadear(elo.hash_anterior, elo.hash_registro) != elo.hash_atual:
        motivos.append("hash_atual do elo não corresponde ao encadeamento recalculado")
    return motivos, recalculado


def executar_auditoria(db: Session, executor: Usuario) -> AuditoriaHash:
    elos = db.execute(select(RegistroHash).order_by(RegistroHash.id)).scalars().all()
    divergencias: list[dict] = []
    anterior = HASH_GENESIS
    for elo in elos:
        motivos, _ = verificar_elo(db, elo, anterior)
        for motivo in motivos:
            divergencias.append(
                {"registro_id": elo.id, "entidade": elo.entidade, "entidade_id": elo.entidade_id, "motivo": motivo}
            )
        anterior = elo.hash_atual

    registrados = {(e.entidade, e.entidade_id) for e in elos}
    for entidade, (modelo, _) in ENTIDADES.items():
        for (rid,) in db.execute(select(modelo.id)).all():
            if (entidade, rid) not in registrados:
                divergencias.append(
                    {"registro_id": 0, "entidade": entidade, "entidade_id": rid,
                     "motivo": "Registro protegido sem elo correspondente na cadeia de HASH"}
                )

    elos_divergentes = {(d["entidade"], d["entidade_id"]) for d in divergencias}
    total = len(elos) + sum(1 for d in divergencias if d["registro_id"] == 0)
    auditoria = AuditoriaHash(
        executado_por=executor.id,
        total_registros=total,
        registros_integros=total - len(elos_divergentes),
        divergencias=len(divergencias),
        integro=not divergencias,
        detalhes=divergencias,
        criado_em=agora_utc(),
    )
    db.add(auditoria)
    db.commit()
    db.refresh(auditoria)
    return auditoria
