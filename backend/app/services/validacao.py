"""Validação de créditos pelo Auditor (Prompt 08) e situação derivada (Prompt 09).

Um crédito só é VALIDADO com a decisão APROVAR_CREDITO registrada em log_auditoria. Sem decisão, fica
PENDENTE_VALIDACAO: na fila do Auditor e fora do mercado. Créditos novos nascem com o saldo em
carteira_credito.quantidade_bloqueada, liberado na aprovação. Reprovar cancela o crédito. Os triggers
do banco impedem alterar ou apagar o log, então cada crédito recebe uma única decisão imutável.
"""

from decimal import Decimal

from sqlalchemy import Integer, cast, exists, select
from sqlalchemy.orm import Session

from app.core.erros import AcessoNegado, Conflito, NaoEncontrado, RegraViolada
from app.models import (
    CarteiraCredito, Credito, LogAuditoria, Oferta, Perfil, StatusCredito, StatusOferta, StatusProjeto, Usuario,
)
from app.services.creditos import obter_credito
from app.services.logs import registrar_log

APROVAR, REPROVAR = "APROVAR_CREDITO", "REPROVAR_CREDITO"
DECISOES = (APROVAR, REPROVAR)
PENDENTE, VALIDADO, REPROVADO, CANCELADO = "PENDENTE_VALIDACAO", "VALIDADO", "REPROVADO", "CANCELADO"
SITUACOES = (PENDENTE, VALIDADO, REPROVADO, CANCELADO)


def _decisao(*acoes: str):
    return exists().where(
        LogAuditoria.entidade == "credito",
        LogAuditoria.acao.in_(acoes),
        cast(LogAuditoria.id_registro_afetado, Integer) == Credito.id_credito,
    )


def filtro_situacao(situacao: str):
    nao_cancelado = Credito.status != StatusCredito.CANCELADO.value
    return {
        PENDENTE: nao_cancelado & ~_decisao(*DECISOES),
        VALIDADO: nao_cancelado & _decisao(APROVAR),
        REPROVADO: _decisao(REPROVAR),
        CANCELADO: (Credito.status == StatusCredito.CANCELADO.value) & ~_decisao(REPROVAR),
    }[situacao]


def filtro_disponivel():
    """Validado, não cancelado e com saldo livre em alguma carteira."""
    return filtro_situacao(VALIDADO) & exists().where(
        CarteiraCredito.id_credito == Credito.id_credito, CarteiraCredito.quantidade_disponivel > 0)


def _decisoes(db: Session, ids: list[int]) -> dict[int, str]:
    linhas = db.execute(select(LogAuditoria.id_registro_afetado, LogAuditoria.acao).where(
        LogAuditoria.entidade == "credito", LogAuditoria.acao.in_(DECISOES),
        LogAuditoria.id_registro_afetado.in_([str(i) for i in ids])).order_by(LogAuditoria.id_log)).all()
    return {int(i): acao for i, acao in linhas}


def situacao_de(credito: Credito, acao: str | None) -> str:
    if acao == REPROVAR:
        return REPROVADO
    if credito.status == StatusCredito.CANCELADO.value:
        return CANCELADO
    return VALIDADO if acao == APROVAR else PENDENTE


def anotar(db: Session, creditos: list[Credito]) -> list[Credito]:
    """Preenche os campos derivados `situacao` e `validacao` (PENDENTE, APROVADO, REPROVADO ou None)."""
    if not creditos:
        return creditos
    decisoes = _decisoes(db, [c.id_credito for c in creditos])
    for c in creditos:
        c.situacao = situacao_de(c, decisoes.get(c.id_credito))
        c.validacao = {PENDENTE: "PENDENTE", VALIDADO: "APROVADO", REPROVADO: "REPROVADO"}.get(c.situacao)
    return creditos


def esta_validado(db: Session, credito: Credito) -> bool:
    return situacao_de(credito, _decisoes(db, [credito.id_credito]).get(credito.id_credito)) == VALIDADO


def exigir_validado(db: Session, credito: Credito) -> None:
    """Só créditos aprovados pelo Auditor e não cancelados podem ser anunciados, vendidos ou transferidos."""
    if credito.status == StatusCredito.CANCELADO.value:
        raise RegraViolada("Crédito cancelado não pode ser comercializado", "CREDITO_CANCELADO")
    if not esta_validado(db, credito):
        raise RegraViolada("Crédito aguardando validação do auditor", "CREDITO_NAO_VALIDADO")


def pendentes(db: Session) -> list[Credito]:
    consulta = select(Credito).where(filtro_situacao(PENDENTE)).order_by(Credito.id_credito)
    return anotar(db, list(db.execute(consulta).unique().scalars().all()))


def decidir(db: Session, id_credito: int, aprovado: bool, justificativa: str, auditor: Usuario,
            ip: str | None = None) -> Credito:
    id_empresa_auditor = auditor.id_empresa
    # Encerra o snapshot aberto pela autenticação: após esperar o bloqueio do crédito, a checagem de
    # decisão anterior precisa enxergar o que outro auditor acabou de gravar.
    db.rollback()
    credito = obter_credito(db, id_credito, bloquear=True)
    projeto = credito.projeto
    if id_empresa_auditor is not None and id_empresa_auditor == projeto.id_empresa:
        raise AcessoNegado("O auditor não pode validar créditos da própria empresa", "CONFLITO_DE_INTERESSE")
    if credito.status == StatusCredito.CANCELADO.value or credito.id_credito in _decisoes(db, [id_credito]):
        raise Conflito("Este crédito não está aguardando validação", "VALIDACAO_ENCERRADA")
    if aprovado and projeto.status != StatusProjeto.APROVADO.value:
        raise RegraViolada("Só é possível aprovar créditos de projetos aprovados", "PROJETO_NAO_APROVADO")
    cart = db.execute(select(CarteiraCredito).where(
        CarteiraCredito.id_credito == id_credito, CarteiraCredito.id_empresa == projeto.id_empresa,
    ).with_for_update(of=CarteiraCredito).execution_options(populate_existing=True)).unique().scalar_one_or_none()
    liberada = cart.quantidade_bloqueada if cart else Decimal("0")
    if cart is not None:
        cart.quantidade_bloqueada = Decimal("0")
        if aprovado:
            cart.quantidade_disponivel += liberada
    if not aprovado:
        credito.status = StatusCredito.CANCELADO.value
        for oferta in db.execute(select(Oferta).where(
                Oferta.id_credito == id_credito, Oferta.status == StatusOferta.ATIVA.value)).scalars():
            oferta.status = StatusOferta.CANCELADA.value
    registrar_log(db, auditor, APROVAR if aprovado else REPROVAR, "credito", id_credito, {
        "decisao": "APROVADO" if aprovado else "REPROVADO",
        "justificativa": justificativa,
        "quantidade_tco2e": str(credito.quantidade_tco2e),
        "quantidade_liberada": str(liberada) if aprovado else "0",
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
