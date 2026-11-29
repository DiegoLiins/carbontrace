"""RF08/RF09 — Indicadores e relatórios ambientais calculados no MySQL. Critérios em docs/criterios-co2.md.

Unidades: "créditos" = lotes emitidos (contagem); tCO₂e = toneladas de CO₂ equivalente (soma de quantidade_tco2e);
valores em R$ só nas vendas. CO₂ evitado = tCO₂e de créditos VALIDADO (aprovação do Auditor registrada, não cancelados).
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import and_, case, func, select
from sqlalchemy.orm import Session

from app.models import (
    CarteiraCredito, Certificadora, Credito, Empresa, ItemTransacao, Monitoramento, Oferta, Projeto, RegistroEmissao,
    Transacao, Usuario,
)
from app.services import validacao
from app.services.projetos import filtro_visibilidade

D0 = Decimal("0")
PENDENTES_PROJETO = ("EM_ANALISE", "AGUARDANDO_CERTIFICACAO")
COMPRA_CONCLUIDA = and_(Transacao.status == "CONCLUIDA", Transacao.tipo == "COMPRA_VENDA")


def _dec(v) -> Decimal:
    return Decimal(v or 0)


def _mes(coluna):
    return func.date_format(coluna, "%Y-%m")


def situacao_sql():
    """Situação derivada (Prompt 09) como expressão SQL, para agrupar no banco."""
    return case((validacao.filtro_situacao(validacao.REPROVADO), validacao.REPROVADO),
                (validacao.filtro_situacao(validacao.CANCELADO), validacao.CANCELADO),
                (validacao.filtro_situacao(validacao.VALIDADO), validacao.VALIDADO),
                else_=validacao.PENDENTE)


def _par(creditos=0, tco2e=None) -> dict:
    return {"creditos": int(creditos or 0), "tco2e": _dec(tco2e)}


def dashboard(db: Session) -> dict:
    projetos = dict(db.execute(select(Projeto.status, func.count()).group_by(Projeto.status)).all())
    sit = situacao_sql().label("sit")
    por_situacao = {s: _par(n, t) for s, n, t in db.execute(
        select(sit, func.count(), func.sum(Credito.quantidade_tco2e)).group_by("sit")).all()}
    gerados = db.execute(select(func.count(), func.sum(Credito.quantidade_tco2e))).one()
    validado = validacao.filtro_situacao(validacao.VALIDADO)
    disponiveis = db.execute(
        select(func.count(func.distinct(Credito.id_credito)), func.sum(CarteiraCredito.quantidade_disponivel))
        .join(CarteiraCredito, CarteiraCredito.id_credito == Credito.id_credito)
        .where(validado, CarteiraCredito.quantidade_disponivel > 0)).one()
    anunciados = db.execute(
        select(func.count(func.distinct(Oferta.id_credito)), func.sum(Oferta.quantidade_restante))
        .join(Credito, Credito.id_credito == Oferta.id_credito).where(Oferta.status == "ATIVA", validado)).one()
    vendido = db.execute(
        select(func.count(func.distinct(ItemTransacao.id_credito)), func.sum(ItemTransacao.quantidade),
               func.sum(ItemTransacao.quantidade * ItemTransacao.preco_unitario))
        .join(Transacao, Transacao.id_transacao == ItemTransacao.id_transacao).where(COMPRA_CONCLUIDA)).one()
    transacoes = dict(db.execute(select(Transacao.status, func.count()).group_by(Transacao.status)).all())
    por_tipo_transacao = dict(db.execute(select(Transacao.tipo, func.count()).group_by(Transacao.tipo)).all())
    emissoes_mes = db.execute(
        select(_mes(Credito.data_emissao).label("m"), func.count(), func.sum(Credito.quantidade_tco2e),
               func.sum(case((validado, Credito.quantidade_tco2e), else_=0)))
        .group_by("m").order_by("m")).all()
    trans_mes = db.execute(
        select(_mes(Transacao.data_transacao).label("m"), func.count(func.distinct(Transacao.id_transacao)),
               func.sum(ItemTransacao.quantidade), func.sum(ItemTransacao.quantidade * ItemTransacao.preco_unitario))
        .join(ItemTransacao, ItemTransacao.id_transacao == Transacao.id_transacao)
        .where(COMPRA_CONCLUIDA).group_by("m").order_by("m")).all()
    por_tipo = db.execute(
        select(func.coalesce(Projeto.tipo, "Não informado"), func.count(Credito.id_credito), func.sum(Credito.quantidade_tco2e))
        .join(Projeto, Projeto.id_projeto == Credito.id_projeto).where(validado).group_by(Projeto.tipo)).all()
    vend_proj = (select(Credito.id_projeto.label("id_projeto"), func.sum(ItemTransacao.quantidade).label("qtd"))
                 .join(ItemTransacao, ItemTransacao.id_credito == Credito.id_credito)
                 .join(Transacao, Transacao.id_transacao == ItemTransacao.id_transacao)
                 .where(COMPRA_CONCLUIDA).group_by(Credito.id_projeto).subquery())
    val_proj = (select(Credito.id_projeto.label("id_projeto"), func.sum(Credito.quantidade_tco2e).label("qtd"))
                .where(validado).group_by(Credito.id_projeto).subquery())
    top = db.execute(
        select(Projeto.id_projeto, Projeto.nome, val_proj.c.qtd, func.coalesce(vend_proj.c.qtd, 0))
        .join(val_proj, val_proj.c.id_projeto == Projeto.id_projeto)
        .outerjoin(vend_proj, vend_proj.c.id_projeto == Projeto.id_projeto)
        .order_by(val_proj.c.qtd.desc(), Projeto.id_projeto).limit(8)).all()
    co2 = por_situacao.get(validacao.VALIDADO, _par())["tco2e"]
    return {
        "projetos": {
            "total": sum(projetos.values()),
            "pendentes": sum(projetos.get(s, 0) for s in PENDENTES_PROJETO),
            "aprovados": projetos.get("APROVADO", 0),
            "rejeitados": projetos.get("REJEITADO", 0),
            "suspensos": projetos.get("SUSPENSO", 0),
            "por_status": projetos,
        },
        "creditos": {
            "gerados": _par(*gerados),
            "validados": por_situacao.get(validacao.VALIDADO, _par()),
            "disponiveis": _par(*disponiveis),
            "anunciados": _par(*anunciados),
            "comercializados": _par(vendido[0], vendido[1]),
            "por_situacao": [{"situacao": s, **por_situacao.get(s, _par())} for s in validacao.SITUACOES],
        },
        "transacoes": {
            "total": sum(transacoes.values()),
            "por_status": transacoes,
            "por_tipo": por_tipo_transacao,
            "valor_total": _dec(vendido[2]).quantize(Decimal("0.01")),
        },
        "co2_evitado_tco2e": co2,
        "evolucao_emissoes": [{"mes": m, "creditos": n, "tco2e": _dec(t), "validado_tco2e": _dec(v)}
                              for m, n, t, v in emissoes_mes],
        "evolucao_transacoes": [{"mes": m, "transacoes": n, "tco2e": _dec(t), "valor": _dec(v).quantize(Decimal("0.01"))}
                                for m, n, t, v in trans_mes],
        "por_tipo_projeto": [{"tipo": t, "creditos": n, "tco2e": _dec(q)} for t, n, q in por_tipo],
        "top_projetos": [{"id_projeto": i, "nome": n, "validado_tco2e": _dec(e), "comercializado_tco2e": _dec(c)}
                         for i, n, e, c in top],
    }


@dataclass
class Filtros:
    data_inicio: date | None = None
    data_fim: date | None = None
    id_projeto: int | None = None
    tipo: str | None = None
    status_projeto: str | None = None
    id_empresa: int | None = None
    id_certificadora: int | None = None
    origem: str | None = None
    situacao: str | None = None


def _cond_projeto(f: Filtros, usuario: Usuario) -> list:
    cond = []
    visivel = filtro_visibilidade(usuario)
    if visivel is not None:
        cond.append(visivel)
    for coluna, valor in ((Projeto.id_projeto, f.id_projeto), (Projeto.tipo, f.tipo), (Projeto.status, f.status_projeto),
                          (Projeto.id_empresa, f.id_empresa), (Projeto.id_certificadora, f.id_certificadora)):
        if valor is not None:
            cond.append(coluna == valor)
    return cond


def _cond_credito(f: Filtros) -> list:
    cond = []
    if f.origem:
        cond.append(Credito.origem_emissao == f.origem)
    if f.situacao:
        cond.append(validacao.filtro_situacao(f.situacao))
    return cond


def _periodo(coluna, f: Filtros) -> list:
    cond = []
    if f.data_inicio:
        cond.append(func.date(coluna) >= f.data_inicio)
    if f.data_fim:
        cond.append(func.date(coluna) <= f.data_fim)
    return cond


def _vazio() -> dict:
    return {"creditos": 0, "gerado_tco2e": D0, "validado_tco2e": D0, "pendente_tco2e": D0, "reprovado_tco2e": D0,
            "cancelado_tco2e": D0, "comercializado_tco2e": D0, "valor_comercializado": D0, "transacoes": 0}


_CAMPO_SITUACAO = {validacao.VALIDADO: "validado_tco2e", validacao.PENDENTE: "pendente_tco2e",
                   validacao.REPROVADO: "reprovado_tco2e", validacao.CANCELADO: "cancelado_tco2e"}


def relatorio(db: Session, usuario: Usuario, f: Filtros) -> dict:
    """Relatório ambiental filtrado. Período: créditos pela data de emissão; vendas pela data da transação;
    medições pela data do registro. Respeita a visibilidade de projetos do usuário."""
    cp, cc = _cond_projeto(f, usuario), _cond_credito(f)
    projetos = db.execute(
        select(Projeto.id_projeto, Projeto.nome, Projeto.tipo, Projeto.status, Projeto.id_empresa, Empresa.razao_social,
               Certificadora.nome)
        .join(Empresa, Empresa.id_empresa == Projeto.id_empresa)
        .outerjoin(Certificadora, Certificadora.id_certificadora == Projeto.id_certificadora)
        .where(*cp).order_by(Projeto.id_projeto)).all()
    sit = situacao_sql().label("sit")
    emitidos = db.execute(
        select(Projeto.id_projeto, func.coalesce(Projeto.tipo, "Não informado").label("tp"), _mes(Credito.data_emissao).label("m"),
               sit, func.count(), func.sum(Credito.quantidade_tco2e))
        .join(Projeto, Projeto.id_projeto == Credito.id_projeto)
        .where(*cp, *cc, *_periodo(Credito.data_emissao, f)).group_by(Projeto.id_projeto, "tp", "m", "sit")).all()
    vendas = db.execute(
        select(Projeto.id_projeto, func.coalesce(Projeto.tipo, "Não informado").label("tp"), _mes(Transacao.data_transacao).label("m"),
               func.count(func.distinct(Transacao.id_transacao)), func.sum(ItemTransacao.quantidade),
               func.sum(ItemTransacao.quantidade * ItemTransacao.preco_unitario))
        .select_from(ItemTransacao)
        .join(Transacao, Transacao.id_transacao == ItemTransacao.id_transacao)
        .join(Credito, Credito.id_credito == ItemTransacao.id_credito)
        .join(Projeto, Projeto.id_projeto == Credito.id_projeto)
        .where(COMPRA_CONCLUIDA, *cp, *cc, *_periodo(Transacao.data_transacao, f))
        .group_by(Projeto.id_projeto, "tp", "m")).all()
    total_transacoes = db.scalar(
        select(func.count(func.distinct(Transacao.id_transacao))).select_from(ItemTransacao)
        .join(Transacao, Transacao.id_transacao == ItemTransacao.id_transacao)
        .join(Credito, Credito.id_credito == ItemTransacao.id_credito)
        .join(Projeto, Projeto.id_projeto == Credito.id_projeto)
        .where(COMPRA_CONCLUIDA, *cp, *cc, *_periodo(Transacao.data_transacao, f)))
    medicoes = db.execute(
        select(Projeto.id_projeto, RegistroEmissao.tipo, func.sum(RegistroEmissao.quantidade_tco2e))
        .join(Monitoramento, Monitoramento.id_monitoramento == RegistroEmissao.id_monitoramento)
        .join(Projeto, Projeto.id_projeto == Monitoramento.id_projeto)
        .where(Monitoramento.status == "APROVADO", *cp, *_periodo(RegistroEmissao.data_registro, f))
        .group_by(Projeto.id_projeto, RegistroEmissao.tipo)).all()
    qtd_monit = dict(db.execute(
        select(Projeto.id_projeto, func.count(func.distinct(Monitoramento.id_monitoramento)))
        .join(RegistroEmissao, RegistroEmissao.id_monitoramento == Monitoramento.id_monitoramento)
        .join(Projeto, Projeto.id_projeto == Monitoramento.id_projeto)
        .where(Monitoramento.status == "APROVADO", *cp, *_periodo(RegistroEmissao.data_registro, f))
        .group_by(Projeto.id_projeto)).all())

    por_projeto = {p[0]: {"id_projeto": p[0], "nome": p[1], "tipo": p[2], "status": p[3], "id_empresa": p[4],
                          "empresa": p[5], "certificadora": p[6], **_vazio()} for p in projetos}
    por_mes: dict[str, dict] = {}
    por_tipo: dict[str, dict] = {}
    totais = _vazio()
    for pid, tp, mes, situacao, n, t in emitidos:
        for alvo in (por_projeto.get(pid), por_mes.setdefault(mes, {"mes": mes, **_vazio()}),
                     por_tipo.setdefault(tp, {"tipo": tp, **_vazio()}), totais):
            if alvo is None:
                continue
            alvo["creditos"] += n
            alvo["gerado_tco2e"] += _dec(t)
            alvo[_CAMPO_SITUACAO[situacao]] += _dec(t)
    for pid, tp, mes, n, q, v in vendas:
        for alvo in (por_projeto.get(pid), por_mes.setdefault(mes, {"mes": mes, **_vazio()}),
                     por_tipo.setdefault(tp, {"tipo": tp, **_vazio()})):
            if alvo is None:
                continue
            alvo["transacoes"] += n
            alvo["comercializado_tco2e"] += _dec(q)
            alvo["valor_comercializado"] += _dec(v)
        totais["comercializado_tco2e"] += _dec(q)
        totais["valor_comercializado"] += _dec(v)
    totais["transacoes"] = int(total_transacoes or 0)

    monit: dict[int, dict] = {}
    for pid, tipo, q in medicoes:
        linha = monit.setdefault(pid, {"id_projeto": pid, "nome": por_projeto[pid]["nome"], "monitoramentos": qtd_monit.get(pid, 0),
                                       "emissao_tco2e": D0, "reducao_tco2e": D0, "remocao_tco2e": D0})
        linha[f"{tipo.lower()}_tco2e"] += _dec(q)
    for linha in monit.values():
        linha["saldo_liquido_tco2e"] = linha["reducao_tco2e"] + linha["remocao_tco2e"] - linha["emissao_tco2e"]

    for linha in [*por_projeto.values(), *por_mes.values(), *por_tipo.values(), totais]:
        linha["valor_comercializado"] = linha["valor_comercializado"].quantize(Decimal("0.01"))
    totais["co2_evitado_tco2e"] = totais["validado_tco2e"]
    return {
        "filtros": {k: v for k, v in vars(f).items() if v is not None},
        "totais": totais,
        "por_projeto": list(por_projeto.values()),
        "por_mes": [por_mes[m] for m in sorted(por_mes)],
        "por_tipo": sorted(por_tipo.values(), key=lambda x: x["tipo"]),
        "monitoramentos": [monit[p] for p in sorted(monit)],
    }


def saldo_empresa(db: Session, id_empresa: int) -> Decimal:
    return _dec(db.scalar(select(func.sum(CarteiraCredito.quantidade_disponivel)).where(CarteiraCredito.id_empresa == id_empresa)))
