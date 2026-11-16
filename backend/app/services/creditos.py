"""RF03/RF04 — Créditos, carteiras e anúncios (ofertas com preço)."""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.erros import AcessoNegado, Conflito, RegraViolada
from app.models import (
    CarteiraCredito, Credito, ItemTransacao, Oferta, Perfil, Projeto, StatusCredito, StatusOferta, StatusTransacao,
    Transacao, Usuario, agora_utc,
)
from app.repositories.comum import obter
from app.services.logs import registrar_log
from app.services.usuarios import exigir_empresa_ativa


def obter_credito(db: Session, id_credito: int, bloquear: bool = False) -> Credito:
    return obter(db, Credito, id_credito, "Crédito não encontrado", bloquear)


def listar(db: Session, id_projeto: int | None = None, status: str | None = None, origem: str | None = None,
           situacao: str | None = None, disponiveis: bool = False) -> list[Credito]:
    from app.services import validacao

    consulta = select(Credito).order_by(Credito.id_credito.desc())
    if id_projeto:
        consulta = consulta.where(Credito.id_projeto == id_projeto)
    if origem:
        consulta = consulta.where(Credito.origem_emissao == origem)
    if situacao:
        consulta = consulta.where(validacao.filtro_situacao(situacao))
    if disponiveis:
        consulta = consulta.where(validacao.filtro_disponivel())
    if status:
        consulta = consulta.where(Credito.status == status)
    return list(db.execute(consulta).unique().scalars().all())


def carteira(db: Session, id_empresa: int) -> list[CarteiraCredito]:
    return list(db.execute(select(CarteiraCredito).where(CarteiraCredito.id_empresa == id_empresa)
                           .order_by(CarteiraCredito.id_credito)).unique().scalars().all())


def carteiras_do_credito(db: Session, id_credito: int) -> list[CarteiraCredito]:
    return list(db.execute(select(CarteiraCredito).where(CarteiraCredito.id_credito == id_credito)
                           .order_by(CarteiraCredito.id_empresa)).unique().scalars().all())


def atualizar_status(db: Session, credito: Credito) -> None:
    """DISPONIVEL enquanto a empresa emissora tiver saldo; VENDIDO quando todo o saldo saiu dela."""
    if credito.status == StatusCredito.CANCELADO.value:
        return
    saldo_emissora = db.scalar(select(CarteiraCredito.quantidade_disponivel).where(
        CarteiraCredito.id_credito == credito.id_credito,
        CarteiraCredito.id_empresa == select(Projeto.id_empresa).where(Projeto.id_projeto == credito.id_projeto).scalar_subquery(),
    )) or Decimal("0")
    credito.status = (StatusCredito.DISPONIVEL if saldo_emissora > 0 else StatusCredito.VENDIDO).value


def cancelar(db: Session, id_credito: int, admin: Usuario) -> Credito:
    credito = obter_credito(db, id_credito, bloquear=True)
    if credito.status == StatusCredito.CANCELADO.value:
        raise Conflito("Crédito já cancelado", "STATUS_INVALIDO")
    pendente = db.scalar(select(func.count()).select_from(ItemTransacao).join(Transacao).where(
        ItemTransacao.id_credito == id_credito, Transacao.status == StatusTransacao.PENDENTE.value))
    if pendente:
        raise Conflito("Há transações pendentes com este crédito", "TRANSACAO_PENDENTE")
    credito.status = StatusCredito.CANCELADO.value
    for oferta in db.execute(select(Oferta).where(Oferta.id_credito == id_credito, Oferta.status == "ATIVA")).scalars():
        oferta.status = StatusOferta.CANCELADA.value
    registrar_log(db, admin, "CANCELAR_CREDITO", "credito", id_credito)
    db.commit()
    return obter_credito(db, id_credito)


# Ofertas ----------------------------------------------------------------------

def listar_ofertas(db: Session, ativas: bool = True, id_empresa: int | None = None, id_credito: int | None = None) -> list[Oferta]:
    consulta = select(Oferta).order_by(Oferta.id_oferta.desc())
    if ativas:
        consulta = consulta.where(Oferta.status == StatusOferta.ATIVA.value)
    if id_empresa:
        consulta = consulta.where(Oferta.id_empresa == id_empresa)
    if id_credito:
        consulta = consulta.where(Oferta.id_credito == id_credito)
    return list(db.execute(consulta).unique().scalars().all())


def ofertas_ativas(db: Session, id_empresa: int, id_credito: int) -> list[Oferta]:
    """Leitura bloqueante: enxerga ofertas confirmadas após o início do snapshot (REPEATABLE READ)."""
    return list(db.execute(select(Oferta).where(
        Oferta.id_empresa == id_empresa, Oferta.id_credito == id_credito, Oferta.status == StatusOferta.ATIVA.value
    ).order_by(Oferta.id_oferta.desc()).with_for_update(of=Oferta)
        .execution_options(populate_existing=True)).unique().scalars())


def quantidade_em_ofertas(db: Session, id_empresa: int, id_credito: int, exceto: int | None = None) -> Decimal:
    consulta = select(func.coalesce(func.sum(Oferta.quantidade_restante), 0)).where(
        Oferta.id_empresa == id_empresa, Oferta.id_credito == id_credito, Oferta.status == StatusOferta.ATIVA.value)
    if exceto:
        consulta = consulta.where(Oferta.id_oferta != exceto)
    return Decimal(db.scalar(consulta))


def criar_oferta(db: Session, dados, usuario: Usuario) -> Oferta:
    empresa = exigir_empresa_ativa(usuario)
    credito = obter_credito(db, dados.id_credito)
    if credito.status == StatusCredito.CANCELADO.value:
        raise RegraViolada("Crédito cancelado não pode ser anunciado")
    cart = db.execute(select(CarteiraCredito).where(
        CarteiraCredito.id_empresa == empresa.id_empresa, CarteiraCredito.id_credito == dados.id_credito
    ).with_for_update(of=CarteiraCredito).execution_options(populate_existing=True)).unique().scalar_one_or_none()
    if cart is None:
        raise AcessoNegado("A empresa não possui este crédito em carteira")
    from app.services import validacao

    validacao.exigir_validado(db, credito)
    anunciado = sum((o.quantidade_restante for o in ofertas_ativas(db, empresa.id_empresa, dados.id_credito)), Decimal("0"))
    if anunciado + dados.quantidade > cart.quantidade_disponivel:
        raise RegraViolada("Quantidade maior que o saldo disponível fora de outros anúncios", "SALDO_INSUFICIENTE")
    oferta = Oferta(id_empresa=empresa.id_empresa, id_credito=dados.id_credito, id_usuario=usuario.id_usuario,
                    quantidade_ofertada=dados.quantidade, quantidade_restante=dados.quantidade,
                    preco_tco2e=dados.preco_tco2e, status=StatusOferta.ATIVA.value, criado_em=agora_utc())
    db.add(oferta)
    db.flush()
    registrar_log(db, usuario, "CRIAR_OFERTA", "oferta", oferta.id_oferta,
                  {"quantidade": str(dados.quantidade), "preco_tco2e": str(dados.preco_tco2e)})
    db.commit()
    return obter(db, Oferta, oferta.id_oferta, "Oferta não encontrada")


def cancelar_oferta(db: Session, id_oferta: int, usuario: Usuario) -> Oferta:
    oferta = obter(db, Oferta, id_oferta, "Oferta não encontrada", bloquear=True)
    if usuario.perfil != Perfil.ADMINISTRADOR.value and usuario.id_empresa != oferta.id_empresa:
        raise AcessoNegado("Apenas a empresa anunciante pode cancelar a oferta")
    if oferta.status != StatusOferta.ATIVA.value:
        raise Conflito("Oferta não está ativa", "STATUS_INVALIDO")
    oferta.status = StatusOferta.CANCELADA.value
    registrar_log(db, usuario, "CANCELAR_OFERTA", "oferta", id_oferta)
    db.commit()
    return obter(db, Oferta, id_oferta, "Oferta não encontrada")
