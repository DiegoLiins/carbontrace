"""HASH do historico_ledger (RF07): SHA-256(hash_anterior + JSON canônico de dados_registro)."""

import hashlib
import json
from datetime import date, datetime
from decimal import Decimal


def _normalizar(valor):
    if isinstance(valor, Decimal):
        return format(valor, "f")
    if isinstance(valor, datetime):
        return valor.replace(microsecond=0, tzinfo=None).isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    if isinstance(valor, dict):
        return {k: _normalizar(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_normalizar(v) for v in valor]
    return valor


def json_canonico(dados: dict) -> str:
    return json.dumps(_normalizar(dados), sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def calcular_hash(hash_anterior: str | None, dados: dict) -> str:
    return hashlib.sha256(((hash_anterior or "") + json_canonico(dados)).encode("utf-8")).hexdigest()


def dados_transacao(t) -> dict:
    """Conteúdo protegido de uma transação concluída. Quantidades com 4 casas e preços com 2, como no banco."""
    aprovacao = next((a for a in reversed(t.auditorias) if a.resultado == "APROVADA"), None)
    return _normalizar({
        "id_transacao": t.id_transacao,
        "tipo": t.tipo,
        "status": t.status,
        "id_empresa_origem": t.id_empresa_origem,
        "id_empresa_destino": t.id_empresa_destino,
        "id_usuario": t.id_usuario,
        "id_oferta": t.id_oferta,
        "data_transacao": t.data_transacao,
        "id_auditoria": aprovacao.id_auditoria if aprovacao else None,
        "id_auditor": aprovacao.id_usuario if aprovacao else None,
        "itens": [
            {
                "id_credito": i.id_credito,
                "codigo_rastreabilidade": i.credito.codigo_rastreabilidade,
                "quantidade": f"{Decimal(i.quantidade):.4f}",
                "preco_unitario": f"{Decimal(i.preco_unitario):.2f}" if i.preco_unitario is not None else None,
            }
            for i in sorted(t.itens, key=lambda i: i.id_credito)
        ],
    })
