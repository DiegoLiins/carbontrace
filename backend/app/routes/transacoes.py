import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import exigir_perfis, usuario_atual
from app.core.hashing import payload_transacao, sha256_payload
from app.models import Perfil, StatusCredito, Transacao, Usuario, agora_utc
from app.repositories.creditos import obter_credito
from app.schemas import CompraEntrada, TransacaoOut
from app.services.ledger import registrar_na_cadeia

router = APIRouter(prefix="/transacoes", tags=["Transações"])

VENDA_DUPLICADA = "Crédito já vendido: um crédito não pode ser vendido mais de uma vez"


@router.post("", response_model=TransacaoOut, status_code=status.HTTP_201_CREATED)
def comprar(
    dados: CompraEntrada,
    db: Session = Depends(get_db),
    comprador: Usuario = Depends(exigir_perfis(Perfil.COMPRADOR)),
):
    """RF04/RF06 — Compra de um crédito ofertado.

    A linha do crédito é bloqueada (SELECT ... FOR UPDATE) para serializar compras concorrentes e
    a restrição UNIQUE(credito_id) em `transacoes` garante, no banco, que não haja venda duplicada.
    """
    try:
        credito = obter_credito(db, dados.credito_id, bloquear=True)
    except OperationalError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Crédito em negociação, tente novamente")
    if credito.status == StatusCredito.VENDIDO.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=VENDA_DUPLICADA)
    if credito.status != StatusCredito.VALIDADO.value or not credito.a_venda or credito.preco_tonelada is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Crédito não está disponível para venda")
    if dados.preco_tonelada is not None and Decimal(dados.preco_tonelada) != Decimal(credito.preco_tonelada):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="O preço do crédito foi alterado. Confira o novo preço antes de comprar",
        )
    if credito.proprietario_id == comprador.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Não é possível comprar o próprio crédito")

    valor_total = (Decimal(credito.toneladas_co2) * Decimal(credito.preco_tonelada)).quantize(Decimal("0.01"))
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
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=VENDA_DUPLICADA)

    credito.status = StatusCredito.VENDIDO.value
    credito.proprietario_id = comprador.id
    credito.a_venda = False
    registrar_na_cadeia(db, "TRANSACAO", transacao.id, transacao.hash_registro)
    db.commit()
    return db.get(Transacao, transacao.id)


@router.get("", response_model=list[TransacaoOut])
def listar(db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    consulta = select(Transacao).order_by(Transacao.id.desc())
    if usuario.perfil not in (Perfil.ADMIN.value, Perfil.AUDITOR.value):
        consulta = consulta.where(or_(Transacao.vendedor_id == usuario.id, Transacao.comprador_id == usuario.id))
    return db.execute(consulta).unique().scalars().all()


@router.get("/{transacao_id}", response_model=TransacaoOut)
def detalhar(transacao_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    transacao = db.get(Transacao, transacao_id)
    if not transacao:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transação não encontrada")
    if usuario.perfil not in (Perfil.ADMIN.value, Perfil.AUDITOR.value) and usuario.id not in (
        transacao.vendedor_id,
        transacao.comprador_id,
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Acesso negado a esta transação")
    return transacao
