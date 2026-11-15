"""RF08/RF09 — Indicadores calculados no banco. Premissas em docs/criterios-co2.md."""

from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import CarteiraCredito, Credito, ItemTransacao, Oferta, Projeto, Transacao, Usuario
from app.services.projetos import filtro_visibilidade

D0 = Decimal("0")
ATIVO = Credito.status != "CANCELADO"


def _dec(v) -> Decimal:
    return Decimal(v or 0)


def _mes(coluna):
    return func.date_format(coluna, "%Y-%m")


def _comercializado():
    """tCO₂e de compras concluídas (transferências não contam como comercialização)."""
    return (select(ItemTransacao.id_credito, func.sum(ItemTransacao.quantidade).label("qtd"),
                   func.sum(ItemTransacao.quantidade * ItemTransacao.preco_unitario).label("valor"))
            .join(Transacao, Transacao.id_transacao == ItemTransacao.id_transacao)
            .where(Transacao.status == "CONCLUIDA", Transacao.tipo == "COMPRA_VENDA")
            .group_by(ItemTransacao.id_credito).subquery())


def dashboard(db: Session) -> dict:
    projetos = dict(db.execute(select(Projeto.status, func.count()).group_by(Projeto.status)).all())
    cred = db.execute(select(func.count(), func.coalesce(func.sum(Credito.quantidade_tco2e), 0)).where(ATIVO)).one()
    por_status = [{"status": s, "creditos": n, "tco2e": _dec(t)} for s, n, t in db.execute(
        select(Credito.status, func.count(), func.sum(Credito.quantidade_tco2e)).group_by(Credito.status)).all()]
    ofertado = db.execute(select(func.count(func.distinct(Oferta.id_credito)), func.coalesce(func.sum(Oferta.quantidade_restante), 0))
                          .where(Oferta.status == "ATIVA")).one()
    com = _comercializado()
    vendido = db.execute(select(func.count(), func.coalesce(func.sum(com.c.qtd), 0), func.coalesce(func.sum(com.c.valor), 0))
                         .select_from(com)).one()
    transacoes = dict(db.execute(select(Transacao.status, func.count()).group_by(Transacao.status)).all())
    emissoes_mes = db.execute(select(_mes(Credito.data_emissao).label("m"), func.count(), func.sum(Credito.quantidade_tco2e))
                              .where(ATIVO).group_by("m").order_by("m")).all()
    trans_mes = db.execute(
        select(_mes(Transacao.data_transacao).label("m"), func.count(func.distinct(Transacao.id_transacao)),
               func.coalesce(func.sum(ItemTransacao.quantidade), 0),
               func.coalesce(func.sum(ItemTransacao.quantidade * ItemTransacao.preco_unitario), 0))
        .join(ItemTransacao, ItemTransacao.id_transacao == Transacao.id_transacao)
        .where(Transacao.status == "CONCLUIDA").group_by("m").order_by("m")).all()
    por_tipo = db.execute(select(func.coalesce(Projeto.tipo, "Não informado"), func.count(Credito.id_credito),
                                 func.sum(Credito.quantidade_tco2e))
                          .join(Projeto, Projeto.id_projeto == Credito.id_projeto).where(ATIVO)
                          .group_by(Projeto.tipo)).all()
    top = db.execute(select(Projeto.id_projeto, Projeto.nome, func.sum(Credito.quantidade_tco2e).label("emitido"),
                            func.coalesce(func.sum(com.c.qtd), 0))
                     .join(Credito, Credito.id_projeto == Projeto.id_projeto)
                     .outerjoin(com, com.c.id_credito == Credito.id_credito).where(ATIVO)
                     .group_by(Projeto.id_projeto, Projeto.nome).order_by(func.sum(Credito.quantidade_tco2e).desc())
                     .limit(8)).all()
    return {
        "projetos": {
            "total": sum(projetos.values()),
            "aguardando_validacao": projetos.get("EM_ANALISE", 0) + projetos.get("AGUARDANDO_CERTIFICACAO", 0),
            "aprovados": projetos.get("APROVADO", 0),
            "por_status": projetos,
        },
        "creditos": {
            "emitidos": {"creditos": cred[0], "tco2e": _dec(cred[1])},
            "ofertados": {"creditos": ofertado[0], "tco2e": _dec(ofertado[1])},
            "comercializados": {"creditos": vendido[0], "tco2e": _dec(vendido[1])},
            "por_status": por_status,
        },
        "transacoes": {
            "total": sum(transacoes.values()),
            "por_status": transacoes,
            "valor_total": _dec(vendido[2]).quantize(Decimal("0.01")),
        },
        "co2_evitado_tco2e": _dec(cred[1]),
        "evolucao_emissoes": [{"mes": m, "creditos": n, "tco2e": _dec(t)} for m, n, t in emissoes_mes],
        "evolucao_transacoes": [{"mes": m, "transacoes": n, "tco2e": _dec(t), "valor": _dec(v).quantize(Decimal("0.01"))}
                                for m, n, t, v in trans_mes],
        "por_tipo_projeto": [{"tipo": t, "creditos": n, "tco2e": _dec(q)} for t, n, q in por_tipo],
        "top_projetos": [{"id_projeto": i, "nome": n, "emitido_tco2e": _dec(e), "comercializado_tco2e": _dec(c)}
                         for i, n, e, c in top],
    }


def relatorio_co2(db: Session, usuario: Usuario) -> list[dict]:
    com = _comercializado()
    consulta = (
        select(Projeto.id_projeto, Projeto.nome, Projeto.tipo, Projeto.status, Projeto.id_empresa,
               func.count(Credito.id_credito),
               func.coalesce(func.sum(case((ATIVO, Credito.quantidade_tco2e), else_=0)), 0),
               func.coalesce(func.sum(com.c.qtd), 0))
        .outerjoin(Credito, Credito.id_projeto == Projeto.id_projeto)
        .outerjoin(com, com.c.id_credito == Credito.id_credito)
        .group_by(Projeto.id_projeto).order_by(Projeto.id_projeto))
    filtro = filtro_visibilidade(usuario)
    if filtro is not None:
        consulta = consulta.where(filtro)
    linhas = db.execute(consulta).all()
    return [{"id_projeto": i, "nome": n, "tipo": t, "status": s, "id_empresa": e, "creditos": c,
             "emitido_tco2e": _dec(em), "comercializado_tco2e": _dec(co)} for i, n, t, s, e, c, em, co in linhas]


def saldo_empresa(db: Session, id_empresa: int) -> Decimal:
    return _dec(db.scalar(select(func.sum(CarteiraCredito.quantidade_disponivel)).where(CarteiraCredito.id_empresa == id_empresa)))
