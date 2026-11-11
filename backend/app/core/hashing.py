"""Funções de HASH usadas na geração dos registros e na auditoria de integridade (RF07)."""

import hashlib
import json
from datetime import datetime
from decimal import Decimal

HASH_GENESIS = "0" * 64


def _normalizar(valor):
    if isinstance(valor, Decimal):
        return f"{valor:.2f}"
    if isinstance(valor, float):
        return f"{Decimal(str(valor)):.2f}"
    if isinstance(valor, datetime):
        return valor.replace(microsecond=0, tzinfo=None).isoformat()
    return valor


def sha256_payload(payload: dict) -> str:
    canonico = json.dumps(
        {k: _normalizar(v) for k, v in payload.items()},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()


def encadear(hash_anterior: str, hash_registro: str) -> str:
    return hashlib.sha256(f"{hash_anterior}{hash_registro}".encode("utf-8")).hexdigest()


def payload_credito(c) -> dict:
    return {
        "entidade": "CREDITO",
        "codigo_serial": c.codigo_serial,
        "projeto_id": c.projeto_id,
        "ano_referencia": c.ano_referencia,
        "toneladas_co2": c.toneladas_co2,
        "criado_em": c.criado_em,
    }


def payload_validacao(v) -> dict:
    return {
        "entidade": "VALIDACAO",
        "credito_id": v.credito_id,
        "auditor_id": v.auditor_id,
        "resultado": v.resultado,
        "parecer": v.parecer or "",
        "criado_em": v.criado_em,
    }


def payload_transacao(t) -> dict:
    return {
        "entidade": "TRANSACAO",
        "codigo": t.codigo,
        "credito_id": t.credito_id,
        "vendedor_id": t.vendedor_id,
        "comprador_id": t.comprador_id,
        "toneladas_co2": t.toneladas_co2,
        "preco_tonelada": t.preco_tonelada,
        "valor_total": t.valor_total,
        "criado_em": t.criado_em,
    }
