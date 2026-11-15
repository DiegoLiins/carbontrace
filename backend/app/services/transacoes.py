import uuid
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.core.erros import AcessoNegado, Conflito, NaoEncontrado, RegraViolada
from app.core.hashing import payload_transacao, sha256_payload
from app.models import Perfil, StatusCredito, Transacao, Usuario, agora_utc
from app.repositories.creditos import obter_credito
from app.services.ledger import registrar_na_cadeia

VENDA_DUPLICADA = "Crédito já vendido: um crédito não pode ser vendido mais de uma vez"
PERFIS_VISAO_GLOBAL = (Perfil.ADMIN.value, Perfil.AUDITOR.value)


def comprar(db: Session, credito_id: int, preco_confirmado: Decimal | None, comprador: Usuario) -> Transacao:
    """RF04/RF06 — Compra de um crédito ofertado, em uma única transação.

    A linha do crédito é bloqueada (SELECT ... FOR UPDATE) para serializar compras concorrentes e
    a restrição de unicidade de `transacoes.credito_id` garante, no banco, que não haja venda duplicada.
    """
    try:
        credito = obter_credito(db, credito_id, bloquear=True)
    except OperationalError:
        db.rollback()
        raise Conflito("Crédito em negociação, tente novamente", "CREDITO_EM_NEGOCIACAO")
    if credito.status == StatusCredito.VENDIDO.value:
        raise Conflito(VENDA_DUPLICADA, "VENDA_DUPLICADA")
    if credito.status != StatusCredito.VALIDADO.value or not credito.a_venda or credito.preco_tonelada is None:
        raise Conflito("Crédito não está disponível para venda", "CREDITO_INDISPONIVEL")
    if preco_confirmado is not None and Decimal(preco_confirmado) != Decimal(credito.preco_tonelada):
        raise Conflito("O preço do crédito foi alterado. Confira o novo preço antes de comprar", "PRECO_ALTERADO")
    if credito.proprietario_id == comprador.id:
        raise RegraViolada("Não é possível comprar o próprio crédito")

    valor_total = (Decimal(credito.toneladas_co2) * Decimal(credito.preco_tonelada)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    transacao = Transacao(
        codigo=f"TX-{uuid.uuid4().hex.upper()}",
        credito_id=credito.id,
        vendedor_id=credito.proprietario_id,
        comprador_id=comprador.id,
        toneladas_co2=credito.toneladas_co2,
        preco_tonelada=credito.preco_tonelada,
        valor_total=valor_total,
        criado_em=agora_utc(),
    )
    transacao.hash_registro = sha256_payload(payload_transacao(transacao))
    db.add(transacao)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise Conflito(VENDA_DUPLICADA, "VENDA_DUPLICADA")

    credito.status = StatusCredito.VENDIDO.value
    credito.proprietario_id = comprador.id
    credito.a_venda = False
    registrar_na_cadeia(db, "TRANSACAO", transacao.id, transacao.hash_registro)
    db.commit()
    return db.get(Transacao, transacao.id)


def listar(db: Session, usuario: Usuario) -> list[Transacao]:
    consulta = select(Transacao).order_by(Transacao.id.desc())
    if usuario.perfil not in PERFIS_VISAO_GLOBAL:
        consulta = consulta.where(or_(Transacao.vendedor_id == usuario.id, Transacao.comprador_id == usuario.id))
    return list(db.execute(consulta).unique().scalars().all())


def detalhar(db: Session, transacao_id: int, usuario: Usuario) -> Transacao:
    transacao = db.get(Transacao, transacao_id)
    if not transacao:
        raise NaoEncontrado("Transação não encontrada")
    if usuario.perfil not in PERFIS_VISAO_GLOBAL and usuario.id not in (transacao.vendedor_id, transacao.comprador_id):
        raise AcessoNegado("Acesso negado a esta transação")
    return transacao
