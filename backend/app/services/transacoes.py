"""RF04/RF05/RF06 — Compras, transferências e auditoria das transações (conclusão atômica)."""

from datetime import timedelta
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.erros import AcessoNegado, Conflito, RegraViolada
from app.models import (
    AuditoriaTransacao, CarteiraCredito, Empresa, ItemTransacao, Oferta, Perfil, ResultadoAuditoria, StatusCredito,
    StatusOferta, StatusTransacao, TipoTransacao, Transacao, Usuario, agora_utc,
)
from app.repositories.comum import obter
from app.services import creditos as svc_creditos
from app.services import ledger, validacao
from app.services.logs import registrar_log
from app.services.usuarios import exigir_empresa_ativa


def obter_transacao(db: Session, id_transacao: int, bloquear: bool = False) -> Transacao:
    return obter(db, Transacao, id_transacao, "Transação não encontrada", bloquear)


def garantir_acesso(t: Transacao, usuario: Usuario) -> None:
    if usuario.perfil in (Perfil.ADMINISTRADOR.value, Perfil.AUDITOR.value):
        return
    if usuario.id_empresa and usuario.id_empresa in (t.id_empresa_origem, t.id_empresa_destino):
        return
    raise AcessoNegado("Transação de outra empresa")


def listar(db: Session, usuario: Usuario, status: str | None = None, papel: str | None = None) -> list[Transacao]:
    consulta = select(Transacao).order_by(Transacao.id_transacao.desc())
    if usuario.perfil not in (Perfil.ADMINISTRADOR.value, Perfil.AUDITOR.value):
        id_emp = usuario.id_empresa or -1
        if papel == "compras":
            consulta = consulta.where(Transacao.id_empresa_destino == id_emp)
        elif papel == "vendas":
            consulta = consulta.where(Transacao.id_empresa_origem == id_emp)
        else:
            consulta = consulta.where(or_(Transacao.id_empresa_origem == id_emp, Transacao.id_empresa_destino == id_emp))
    if status:
        consulta = consulta.where(Transacao.status == status)
    return list(db.execute(consulta).unique().scalars().all())


JANELA_PEDIDO_DUPLICADO = 10


def comprar(db: Session, dados, usuario: Usuario, ip: str | None = None) -> Transacao:
    """Cria a compra PENDENTE a partir de um anúncio. O saldo só muda na aprovação do auditor."""
    empresa = exigir_empresa_ativa(usuario)
    # Encerra o snapshot (REPEATABLE READ): a trava no anúncio serializa pedidos simultâneos e a leitura
    # seguinte já enxerga os pedidos confirmados por quem segurava a trava.
    db.commit()
    oferta = obter(db, Oferta, dados.id_oferta, "Oferta não encontrada", bloquear=True)
    if oferta.status != StatusOferta.ATIVA.value:
        raise Conflito("Oferta não está mais ativa", "OFERTA_INDISPONIVEL")
    if oferta.id_empresa == empresa.id_empresa:
        raise RegraViolada("A empresa não pode comprar o próprio anúncio")
    if oferta.preco_tco2e != dados.preco_esperado:
        raise Conflito("O preço do anúncio foi alterado. Confira o novo valor.", "PRECO_ALTERADO")
    validacao.exigir_validado(db, svc_creditos.obter_credito(db, oferta.id_credito))
    # Proteção contra clique duplo: pedido idêntico da mesma pessoa nos últimos segundos.
    duplicado = db.scalar(select(Transacao.id_transacao).join(ItemTransacao).where(
        Transacao.id_oferta == oferta.id_oferta, Transacao.id_usuario == usuario.id_usuario,
        Transacao.status == StatusTransacao.PENDENTE.value, ItemTransacao.quantidade == dados.quantidade,
        Transacao.data_transacao > agora_utc() - timedelta(seconds=JANELA_PEDIDO_DUPLICADO)).limit(1))
    if duplicado is not None:
        raise Conflito(f"O pedido #{duplicado}, igual a este, acabou de ser registrado", "PEDIDO_DUPLICADO")
    pedido = svc_creditos.pedidos_pendentes(db, [oferta.id_oferta]).get(oferta.id_oferta, Decimal("0"))
    if dados.quantidade > oferta.quantidade_restante - pedido:
        raise RegraViolada("Quantidade maior que a disponível no anúncio, descontados os pedidos pendentes",
                           "SALDO_INSUFICIENTE")
    t = Transacao(id_empresa_origem=oferta.id_empresa, id_empresa_destino=empresa.id_empresa,
                  id_usuario=usuario.id_usuario, id_oferta=oferta.id_oferta, tipo=TipoTransacao.COMPRA_VENDA.value,
                  status=StatusTransacao.PENDENTE.value, data_transacao=agora_utc())
    db.add(t)
    db.flush()
    db.add(ItemTransacao(id_transacao=t.id_transacao, id_credito=oferta.id_credito, quantidade=dados.quantidade,
                         preco_unitario=oferta.preco_tco2e))
    registrar_log(db, usuario, "SOLICITAR_COMPRA", "transacao", t.id_transacao,
                  {"id_oferta": oferta.id_oferta, "quantidade": str(dados.quantidade)}, ip)
    db.commit()
    return obter_transacao(db, t.id_transacao)


def transferir(db: Session, dados, usuario: Usuario, ip: str | None = None) -> Transacao:
    empresa = exigir_empresa_ativa(usuario)
    destino = obter(db, Empresa, dados.id_empresa_destino, "Empresa de destino não encontrada")
    if destino.id_empresa == empresa.id_empresa:
        raise RegraViolada("A empresa de destino deve ser diferente da origem")
    if destino.status != "ATIVA":
        raise RegraViolada("A empresa de destino não está ativa", "EMPRESA_INATIVA")
    credito = svc_creditos.obter_credito(db, dados.id_credito)
    cart = db.execute(select(CarteiraCredito).where(CarteiraCredito.id_empresa == empresa.id_empresa,
                                                    CarteiraCredito.id_credito == credito.id_credito)).unique().scalar_one_or_none()
    validacao.exigir_validado(db, credito)
    if cart is None or cart.quantidade_disponivel < dados.quantidade:
        raise RegraViolada("Saldo insuficiente na carteira", "SALDO_INSUFICIENTE")
    t = Transacao(id_empresa_origem=empresa.id_empresa, id_empresa_destino=destino.id_empresa,
                  id_usuario=usuario.id_usuario, tipo=TipoTransacao.TRANSFERENCIA.value,
                  status=StatusTransacao.PENDENTE.value, data_transacao=agora_utc(), descricao=dados.descricao)
    db.add(t)
    db.flush()
    db.add(ItemTransacao(id_transacao=t.id_transacao, id_credito=credito.id_credito, quantidade=dados.quantidade))
    registrar_log(db, usuario, "SOLICITAR_TRANSFERENCIA", "transacao", t.id_transacao, None, ip)
    db.commit()
    return obter_transacao(db, t.id_transacao)


def cancelar(db: Session, id_transacao: int, usuario: Usuario) -> Transacao:
    t = obter_transacao(db, id_transacao, bloquear=True)
    if usuario.perfil != Perfil.ADMINISTRADOR.value and t.id_usuario != usuario.id_usuario:
        raise AcessoNegado("Somente quem solicitou pode cancelar")
    if t.status != StatusTransacao.PENDENTE.value:
        raise Conflito("A transação não está pendente", "STATUS_INVALIDO")
    t.status = StatusTransacao.CANCELADA.value
    registrar_log(db, usuario, "CANCELAR_TRANSACAO", "transacao", id_transacao)
    db.commit()
    return obter_transacao(db, id_transacao)


def _carteira(db: Session, id_empresa: int, id_credito: int) -> CarteiraCredito | None:
    return db.execute(select(CarteiraCredito).where(
        CarteiraCredito.id_empresa == id_empresa, CarteiraCredito.id_credito == id_credito
    ).with_for_update(of=CarteiraCredito).execution_options(populate_existing=True)).unique().scalar_one_or_none()


def _ajustar_ofertas(db: Session, id_empresa: int, id_credito: int, saldo: Decimal) -> None:
    """Reduz os anúncios ativos (mais recentes primeiro) para não excederem o saldo restante."""
    db.flush()
    ofertas = svc_creditos.ofertas_ativas(db, id_empresa, id_credito)
    excesso = sum((o.quantidade_restante for o in ofertas), Decimal("0")) - saldo
    for oferta in ofertas:
        if excesso <= 0:
            break
        corte = min(excesso, oferta.quantidade_restante)
        oferta.quantidade_restante -= corte
        excesso -= corte
        if oferta.quantidade_restante == 0:
            oferta.status = StatusOferta.ENCERRADA.value


def _concluir(db: Session, t: Transacao) -> None:
    """Move o saldo. Linhas bloqueadas com FOR UPDATE; os CHECKs impedem saldo negativo."""
    oferta = obter(db, Oferta, t.id_oferta, "Oferta não encontrada", bloquear=True) if t.id_oferta else None
    for item in t.itens:
        credito = svc_creditos.obter_credito(db, item.id_credito, bloquear=True)
        if credito.status == StatusCredito.CANCELADO.value:
            raise Conflito("Crédito cancelado", "CREDITO_CANCELADO")
        if not validacao.esta_validado(db, credito):
            raise Conflito("Crédito sem validação do auditor", "CREDITO_NAO_VALIDADO")
        origem = _carteira(db, t.id_empresa_origem, item.id_credito)
        if origem is None or origem.quantidade_disponivel < item.quantidade:
            raise Conflito("Saldo insuficiente na carteira de origem", "SALDO_INSUFICIENTE")
        if oferta is not None:
            if oferta.status != StatusOferta.ATIVA.value or oferta.quantidade_restante < item.quantidade:
                raise Conflito("O anúncio não tem mais essa quantidade disponível", "SALDO_INSUFICIENTE")
            oferta.quantidade_restante -= item.quantidade
            if oferta.quantidade_restante == 0:
                oferta.status = StatusOferta.ENCERRADA.value
        origem.quantidade_disponivel -= item.quantidade
        _ajustar_ofertas(db, t.id_empresa_origem, item.id_credito, origem.quantidade_disponivel)
        destino = _carteira(db, t.id_empresa_destino, item.id_credito)
        if destino is None:
            db.add(CarteiraCredito(id_empresa=t.id_empresa_destino, id_credito=item.id_credito,
                                   quantidade_disponivel=item.quantidade, quantidade_bloqueada=Decimal("0")))
        else:
            destino.quantidade_disponivel += item.quantidade
        db.flush()
        svc_creditos.atualizar_status(db, credito)
    t.status = StatusTransacao.CONCLUIDA.value


def auditar(db: Session, id_transacao: int, dados, auditor: Usuario, ip: str | None = None) -> Transacao:
    """RF05 — O auditor aprova (concluindo a transação) ou reprova (cancelando)."""
    if dados.resultado == ResultadoAuditoria.PENDENTE:
        raise RegraViolada("Informe APROVADA ou REPROVADA")
    aprovar = dados.resultado == ResultadoAuditoria.APROVADA
    trava = ledger.adquirir_trava() if aprovar else None
    if trava is not None:
        # Encerra o snapshot aberto antes da trava (REPEATABLE READ) para ler o ledger mais recente.
        db.commit()
    try:
        t = obter_transacao(db, id_transacao, bloquear=True)
        if t.status != StatusTransacao.PENDENTE.value:
            raise Conflito("A transação já foi concluída ou cancelada", "VENDA_DUPLICADA")
        auditoria = AuditoriaTransacao(id_transacao=id_transacao, id_usuario=auditor.id_usuario,
                                       resultado=dados.resultado.value, parecer=dados.parecer, data_auditoria=agora_utc())
        db.add(auditoria)
        db.flush()
        if aprovar:
            _concluir(db, t)
            db.flush()
            db.refresh(t)
            ledger.registrar(db, t)
        else:
            t.status = StatusTransacao.CANCELADA.value
        registrar_log(db, auditor, "AUDITAR_TRANSACAO", "transacao", id_transacao,
                      {"resultado": dados.resultado.value, "id_auditoria": auditoria.id_auditoria}, ip)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        if trava is not None:
            ledger.liberar_trava(trava)
    return obter_transacao(db, id_transacao)
