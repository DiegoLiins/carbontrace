"""Simpósio: verificação pública de um registro do ledger (QR Code do certificado) e painel ao vivo das compras dos avaliadores."""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.erros import NaoEncontrado
from app.models import (
    Empresa, HistoricoLedger, ItemTransacao, Oferta, StatusOferta, StatusTransacao, TipoTransacao, Transacao, Usuario,
)
from app.services import ledger


def _itens(t: Transacao) -> list[dict]:
    return [{"projeto": i.credito.projeto.nome, "tipo_projeto": i.credito.projeto.tipo,
             "certificadora": i.credito.projeto.certificadora.nome if i.credito.projeto.certificadora else None,
             "codigo_rastreabilidade": i.credito.codigo_rastreabilidade, "quantidade": i.quantidade} for i in t.itens]


def verificar_publico(db: Session, hash_atual: str) -> dict:
    """Dados públicos mínimos de uma transação registrada no ledger, sem dados pessoais."""
    elo = db.scalar(select(HistoricoLedger).where(HistoricoLedger.hash_atual == hash_atual.lower()).limit(1))
    if elo is None:
        raise NaoEncontrado("Nenhum registro do ledger tem este HASH")
    t = db.get(Transacao, elo.id_transacao)
    v = ledger.verificar_transacao(db, t.id_transacao)
    aprovacao = next((a for a in reversed(t.auditorias) if a.resultado == "APROVADA"), None)
    return {
        "hash_atual": elo.hash_atual, "hash_anterior": elo.hash_anterior, "registrado_em": elo.registrado_em,
        "integro": v["integro"] and v["hash_atual"] == elo.hash_atual, "motivos": v["motivos"],
        "id_transacao": t.id_transacao, "tipo": t.tipo, "status": t.status, "data_transacao": t.data_transacao,
        "data_auditoria": aprovacao.data_auditoria if aprovacao else None,
        "comprador": t.empresa_destino.razao_social, "vendedor": t.empresa_origem.razao_social,
        "quantidade_total": sum((i.quantidade for i in t.itens), Decimal(0)), "itens": _itens(t),
    }


def _resumo(t: Transacao) -> dict:
    item = t.itens[0] if t.itens else None
    return {"id_transacao": t.id_transacao, "status": t.status, "data_transacao": t.data_transacao,
            "solicitante": t.solicitante.nome, "comprador": t.empresa_destino.razao_social,
            "projeto": item.credito.projeto.nome if item else None, "tipo_projeto": item.credito.projeto.tipo if item else None,
            "quantidade": t.quantidade_total, "valor": t.valor_total}


def painel(db: Session, limite: int = 8) -> dict:
    compra = Transacao.tipo == TipoTransacao.COMPRA_VENDA.value
    pendentes = select(Transacao).where(compra, Transacao.status == StatusTransacao.PENDENTE.value)
    fila = db.execute(pendentes.order_by(Transacao.id_transacao).limit(limite)).unique().scalars().all()
    total_fila = db.scalar(select(func.count()).select_from(pendentes.subquery()))
    anuncios = db.scalar(select(func.count()).select_from(Oferta).where(Oferta.status == StatusOferta.ATIVA.value))
    resposta = {"avaliadores": 0, "compras_concluidas": 0, "tco2e_compensadas": Decimal(0), "valor_total": Decimal(0),
                "em_auditoria": total_fila, "anuncios_ativos": anuncios, "ultimas": [], "fila": [_resumo(t) for t in fila]}
    empresa = db.scalar(select(Empresa).where(Empresa.cnpj == get_settings().avaliador_cnpj_empresa))
    if empresa is None:
        return resposta
    resposta["empresa"] = empresa.razao_social
    resposta["avaliadores"] = db.scalar(select(func.count()).select_from(Usuario).where(Usuario.id_empresa == empresa.id_empresa))
    concluidas = (select(func.count(func.distinct(Transacao.id_transacao)), func.coalesce(func.sum(ItemTransacao.quantidade), 0),
                         func.coalesce(func.sum(ItemTransacao.quantidade * ItemTransacao.preco_unitario), 0))
                  .join(ItemTransacao, ItemTransacao.id_transacao == Transacao.id_transacao)
                  .where(compra, Transacao.status == StatusTransacao.CONCLUIDA.value, Transacao.id_empresa_destino == empresa.id_empresa))
    n, tco2e, valor = db.execute(concluidas).one()
    resposta.update(compras_concluidas=n, tco2e_compensadas=tco2e, valor_total=Decimal(valor).quantize(Decimal("0.01")))
    ultimas = db.execute(select(Transacao).where(compra, Transacao.id_empresa_destino == empresa.id_empresa)
                         .order_by(Transacao.id_transacao.desc()).limit(limite)).unique().scalars().all()
    resposta["ultimas"] = [_resumo(t) for t in ultimas]
    return resposta
