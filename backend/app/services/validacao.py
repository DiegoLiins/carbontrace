"""Prompt 08 — Validação de créditos pelo Auditor.

O crédito nasce com todo o saldo em carteira_credito.quantidade_bloqueada (saldo bloqueado não pode ser
anunciado nem transferido). O Auditor aprova (o saldo passa a disponível) ou reprova (o crédito é cancelado),
sempre com justificativa. A decisão fica em log_auditoria, que os triggers do banco impedem de alterar ou apagar.
"""

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.erros import AcessoNegado, Conflito, NaoEncontrado, RegraViolada
from app.models import CarteiraCredito, Credito, LogAuditoria, Perfil, Projeto, StatusCredito, StatusProjeto, Usuario
from app.services.creditos import obter_credito
from app.services.logs import registrar_log

APROVAR, REPROVAR = "APROVAR_CREDITO", "REPROVAR_CREDITO"
DECISOES = (APROVAR, REPROVAR)


def _pendente():
    return (CarteiraCredito.quantidade_bloqueada > 0) & (Credito.status != StatusCredito.CANCELADO.value)


def _join_emissora(consulta):
    return consulta.join(Projeto, Projeto.id_projeto == Credito.id_projeto).join(
        CarteiraCredito,
        (CarteiraCredito.id_credito == Credito.id_credito) & (CarteiraCredito.id_empresa == Projeto.id_empresa),
    )


def anotar(db: Session, creditos: list[Credito]) -> list[Credito]:
    """Preenche credito.validacao: PENDENTE, APROVADO, REPROVADO ou None (sem decisão registrada)."""
    ids = [c.id_credito for c in creditos]
    if not ids:
        return creditos
    pendentes = set(db.scalars(_join_emissora(select(Credito.id_credito)).where(Credito.id_credito.in_(ids), _pendente())))
    decisoes = dict(db.execute(
        select(LogAuditoria.id_registro_afetado, LogAuditoria.acao)
        .where(LogAuditoria.entidade == "credito", LogAuditoria.acao.in_(DECISOES),
               LogAuditoria.id_registro_afetado.in_([str(i) for i in ids]))
        .order_by(LogAuditoria.id_log)
    ).all())
    for c in creditos:
        acao = decisoes.get(str(c.id_credito))
        c.validacao = "PENDENTE" if c.id_credito in pendentes else \
            {APROVAR: "APROVADO", REPROVAR: "REPROVADO"}.get(acao)
    return creditos


def pendentes(db: Session) -> list[Credito]:
    consulta = _join_emissora(select(Credito)).where(_pendente()).order_by(Credito.id_credito)
    return anotar(db, list(db.execute(consulta).unique().scalars().all()))


def decidir(db: Session, id_credito: int, aprovado: bool, justificativa: str, auditor: Usuario,
            ip: str | None = None) -> Credito:
    credito = obter_credito(db, id_credito, bloquear=True)
    projeto = credito.projeto
    if auditor.id_empresa is not None and auditor.id_empresa == projeto.id_empresa:
        raise AcessoNegado("O auditor não pode validar créditos da própria empresa", "CONFLITO_DE_INTERESSE")
    cart = db.execute(select(CarteiraCredito).where(
        CarteiraCredito.id_credito == id_credito, CarteiraCredito.id_empresa == projeto.id_empresa,
    ).with_for_update(of=CarteiraCredito).execution_options(populate_existing=True)).unique().scalar_one_or_none()
    if credito.status == StatusCredito.CANCELADO.value or cart is None or cart.quantidade_bloqueada <= 0:
        raise Conflito("Este crédito não está aguardando validação", "VALIDACAO_ENCERRADA")
    if aprovado and projeto.status != StatusProjeto.APROVADO.value:
        raise RegraViolada("Só é possível aprovar créditos de projetos aprovados", "PROJETO_NAO_APROVADO")
    quantidade = cart.quantidade_bloqueada
    cart.quantidade_bloqueada = Decimal("0")
    if aprovado:
        cart.quantidade_disponivel += quantidade
    else:
        credito.status = StatusCredito.CANCELADO.value
    registrar_log(db, auditor, APROVAR if aprovado else REPROVAR, "credito", id_credito, {
        "decisao": "APROVADO" if aprovado else "REPROVADO",
        "justificativa": justificativa,
        "quantidade_tco2e": str(quantidade),
        "id_projeto": projeto.id_projeto,
        "id_monitoramento": credito.id_monitoramento,
        "codigo_rastreabilidade": credito.codigo_rastreabilidade,
    }, ip)
    db.commit()
    return anotar(db, [obter_credito(db, id_credito)])[0]


def historico(db: Session, id_credito: int | None = None, decisao: str | None = None) -> list[LogAuditoria]:
    consulta = select(LogAuditoria).where(LogAuditoria.entidade == "credito", LogAuditoria.acao.in_(DECISOES))
    if id_credito is not None:
        consulta = consulta.where(LogAuditoria.id_registro_afetado == str(id_credito))
    if decisao:
        consulta = consulta.where(LogAuditoria.acao == (APROVAR if decisao == "APROVADO" else REPROVAR))
    return list(db.execute(consulta.order_by(LogAuditoria.id_log.desc())).unique().scalars().all())


def historico_do_credito(db: Session, id_credito: int, usuario: Usuario) -> list[LogAuditoria]:
    """Administrador, Auditor e a empresa emissora consultam as decisões de um crédito."""
    credito = obter_credito(db, id_credito)
    if usuario.perfil not in (Perfil.ADMINISTRADOR.value, Perfil.AUDITOR.value) \
            and usuario.id_empresa != credito.projeto.id_empresa:
        raise NaoEncontrado("Crédito não encontrado")
    return historico(db, id_credito)
