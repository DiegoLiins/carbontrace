"""Prompt 09 — Resumo de quantidades e histórico de movimentações de um crédito.

Tudo é derivado das tabelas existentes: credito, carteira_credito, oferta, transacao/item_transacao,
historico_ledger e log_auditoria. Nada é gravado aqui.
"""

from datetime import datetime, time
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import (
    CarteiraCredito, HistoricoLedger, ItemTransacao, LogAuditoria, Oferta, Perfil, StatusOferta, Transacao, Usuario,
)
from app.services import validacao
from app.services.creditos import obter_credito

ZERO = Decimal("0")


def resumo(db: Session, id_credito: int) -> dict:
    credito = validacao.anotar(db, [obter_credito(db, id_credito)])[0]
    emissora = credito.projeto.id_empresa
    carteiras = db.execute(select(CarteiraCredito).where(CarteiraCredito.id_credito == id_credito)).unique().scalars().all()
    disponivel = sum((c.quantidade_disponivel for c in carteiras), ZERO)
    bloqueado = sum((c.quantidade_bloqueada for c in carteiras), ZERO)
    na_emissora = sum((c.quantidade_disponivel + c.quantidade_bloqueada for c in carteiras if c.id_empresa == emissora), ZERO)
    anunciado = sum(db.scalars(select(Oferta.quantidade_restante).where(
        Oferta.id_credito == id_credito, Oferta.status == StatusOferta.ATIVA.value)), ZERO)
    return {
        "id_credito": id_credito,
        "situacao": credito.situacao,
        "emitido": credito.quantidade_tco2e,
        "disponivel": disponivel,
        "bloqueado": bloqueado,
        "anunciado": anunciado,
        "na_emissora": na_emissora,
        "em_outras_empresas": disponivel + bloqueado - na_emissora,
        "empresas_com_saldo": sum(1 for c in carteiras if c.quantidade_disponivel + c.quantidade_bloqueada > 0),
        "disponivel_para_venda": credito.situacao == validacao.VALIDADO and disponivel > 0,
        "integro": disponivel + bloqueado <= credito.quantidade_tco2e,
    }


def _logs(db: Session, entidade: str, acoes: tuple[str, ...], ids: list[str]) -> list[LogAuditoria]:
    if not ids:
        return []
    return list(db.execute(select(LogAuditoria).where(
        LogAuditoria.entidade == entidade, LogAuditoria.acao.in_(acoes), LogAuditoria.id_registro_afetado.in_(ids),
    )).unique().scalars().all())


def listar(db: Session, id_credito: int, usuario: Usuario) -> list[dict]:
    """Administrador, Auditor e a empresa emissora veem tudo; as demais, só as transações de que participam."""
    credito = obter_credito(db, id_credito)
    emissora = credito.projeto.empresa
    completo = usuario.perfil in (Perfil.ADMINISTRADOR.value, Perfil.AUDITOR.value) or usuario.id_empresa == emissora.id_empresa
    eventos: list[dict] = [{
        "tipo": "EMISSAO", "data_hora": datetime.combine(credito.data_emissao, time.min),
        "quantidade": credito.quantidade_tco2e, "empresa_destino": emissora,
        "descricao": "Aprovação do projeto" if credito.id_monitoramento is None
        else f"Monitoramento #{credito.id_monitoramento}",
    }]
    for log in _logs(db, "credito", (*validacao.DECISOES, "CANCELAR_CREDITO"), [str(id_credito)]):
        d = log.detalhes or {}
        eventos.append({
            "tipo": {validacao.APROVAR: "VALIDACAO_APROVADA", validacao.REPROVAR: "VALIDACAO_REPROVADA"}.get(log.acao, "CANCELAMENTO"),
            "data_hora": log.data_hora,
            # Justificativa e auditor seguem a mesma regra de /creditos/{id}/validacoes.
            "usuario": log.usuario if completo else None, "descricao": d.get("justificativa") if completo else None,
            "quantidade": d.get("quantidade_liberada", d.get("quantidade_tco2e")) if log.acao == validacao.APROVAR else None,
        })

    consulta_ofertas = select(Oferta).where(Oferta.id_credito == id_credito)
    if not completo:
        consulta_ofertas = consulta_ofertas.where(or_(Oferta.id_empresa == usuario.id_empresa,
                                                      Oferta.status == StatusOferta.ATIVA.value))
    ofertas = list(db.execute(consulta_ofertas).unique().scalars().all())
    for o in ofertas:
        eventos.append({"tipo": "ANUNCIO", "data_hora": o.criado_em, "quantidade": o.quantidade_ofertada,
                        "status": o.status, "empresa_origem": o.empresa, "id_oferta": o.id_oferta,
                        "preco_tco2e": o.preco_tco2e})
    for log in _logs(db, "oferta", ("CANCELAR_OFERTA",), [str(o.id_oferta) for o in ofertas]):
        o = next(x for x in ofertas if str(x.id_oferta) == log.id_registro_afetado)
        eventos.append({"tipo": "ANUNCIO_CANCELADO", "data_hora": log.data_hora, "usuario": log.usuario,
                        "empresa_origem": o.empresa, "id_oferta": o.id_oferta})

    consulta_t = select(Transacao, ItemTransacao.quantidade).join(
        ItemTransacao, ItemTransacao.id_transacao == Transacao.id_transacao).where(ItemTransacao.id_credito == id_credito)
    if not completo:
        id_emp = usuario.id_empresa or -1
        consulta_t = consulta_t.where(or_(Transacao.id_empresa_origem == id_emp, Transacao.id_empresa_destino == id_emp))
    linhas = db.execute(consulta_t).unique().all()
    hashes = dict(db.execute(select(HistoricoLedger.id_transacao, HistoricoLedger.hash_atual).where(
        HistoricoLedger.id_transacao.in_([t.id_transacao for t, _ in linhas]))).all()) if linhas else {}
    for t, quantidade in linhas:
        eventos.append({"tipo": t.tipo, "data_hora": t.data_transacao, "quantidade": quantidade, "status": t.status,
                        "empresa_origem": t.empresa_origem, "empresa_destino": t.empresa_destino,
                        "usuario": t.solicitante, "id_transacao": t.id_transacao, "id_oferta": t.id_oferta,
                        "hash": hashes.get(t.id_transacao)})
    ordem = {"EMISSAO": 0}
    return sorted(eventos, key=lambda e: (ordem.get(e["tipo"], 1), e["data_hora"]))
