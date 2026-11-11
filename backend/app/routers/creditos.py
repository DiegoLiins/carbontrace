import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.hashing import payload_credito, payload_validacao, sha256_payload
from app.deps import exigir_perfis, usuario_atual
from app.models import (
    Credito,
    Perfil,
    Projeto,
    ResultadoValidacao,
    StatusCredito,
    StatusProjeto,
    Usuario,
    Validacao,
    agora_utc,
)
from app.schemas import CreditoGeracao, CreditoOferta, CreditoOut, ValidacaoEntrada, ValidacaoOut
from app.services.ledger import registrar_na_cadeia

router = APIRouter(prefix="/creditos", tags=["Créditos"])


def obter_credito(db: Session, credito_id: int, bloquear: bool = False) -> Credito:
    consulta = select(Credito).where(Credito.id == credito_id)
    if bloquear:
        consulta = consulta.with_for_update()
    credito = db.execute(consulta).unique().scalar_one_or_none()
    if not credito:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Crédito não encontrado")
    return credito


@router.get("", response_model=list[CreditoOut])
def listar(
    status_credito: StatusCredito | None = Query(default=None, alias="status"),
    projeto_id: int | None = None,
    a_venda: bool | None = None,
    meus: bool = False,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    consulta = select(Credito).order_by(Credito.id.desc())
    if status_credito:
        consulta = consulta.where(Credito.status == status_credito.value)
    if projeto_id:
        consulta = consulta.where(Credito.projeto_id == projeto_id)
    if a_venda is not None:
        consulta = consulta.where(Credito.a_venda == a_venda)
    if meus:
        consulta = consulta.where(Credito.proprietario_id == usuario.id)
    return db.execute(consulta).unique().scalars().all()


@router.get("/{credito_id}", response_model=CreditoOut)
def detalhar(credito_id: int, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return obter_credito(db, credito_id)


@router.get("/{credito_id}/validacao", response_model=ValidacaoOut)
def obter_validacao(credito_id: int, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    validacao = db.execute(select(Validacao).where(Validacao.credito_id == credito_id)).unique().scalar_one_or_none()
    if not validacao:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Crédito ainda não validado")
    return validacao


@router.post("", response_model=CreditoOut, status_code=status.HTTP_201_CREATED)
def gerar(
    dados: CreditoGeracao,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(exigir_perfis(Perfil.VENDEDOR, Perfil.ADMIN)),
):
    """RF03 — Registra a geração de créditos de um projeto (status inicial PENDENTE)."""
    projeto = db.get(Projeto, dados.projeto_id)
    if not projeto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Projeto não encontrado")
    if usuario.perfil != Perfil.ADMIN.value and projeto.proprietario_id != usuario.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Apenas o proprietário do projeto pode gerar créditos")
    if projeto.status != StatusProjeto.ATIVO.value:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Projeto inativo não pode gerar créditos")

    credito = Credito(
        codigo_serial=f"CT-{projeto.id:05d}-{dados.ano_referencia}-{uuid.uuid4().hex[:12].upper()}",
        projeto_id=projeto.id,
        ano_referencia=dados.ano_referencia,
        toneladas_co2=dados.toneladas_co2,
        status=StatusCredito.PENDENTE.value,
        proprietario_id=projeto.proprietario_id,
        a_venda=False,
        criado_em=agora_utc(),
    )
    credito.hash_registro = sha256_payload(payload_credito(credito))
    db.add(credito)
    db.flush()
    registrar_na_cadeia(db, "CREDITO", credito.id, credito.hash_registro)
    db.commit()
    return obter_credito(db, credito.id)


@router.post("/{credito_id}/validar", response_model=ValidacaoOut, status_code=status.HTTP_201_CREATED)
def validar(
    credito_id: int,
    dados: ValidacaoEntrada,
    db: Session = Depends(get_db),
    auditor: Usuario = Depends(exigir_perfis(Perfil.AUDITOR)),
):
    """RF05 — Validação (aprovação/rejeição) do crédito pelo auditor. Cada crédito é validado uma única vez."""
    credito = obter_credito(db, credito_id, bloquear=True)
    if credito.status != StatusCredito.PENDENTE.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Crédito já foi validado")
    if credito.proprietario_id == auditor.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Auditor não pode validar crédito próprio")

    validacao = Validacao(
        credito_id=credito.id,
        auditor_id=auditor.id,
        resultado=dados.resultado.value,
        parecer=(dados.parecer or "").strip() or None,
        criado_em=agora_utc(),
    )
    validacao.hash_registro = sha256_payload(payload_validacao(validacao))
    credito.status = (
        StatusCredito.VALIDADO.value if dados.resultado == ResultadoValidacao.APROVADO else StatusCredito.REJEITADO.value
    )
    db.add(validacao)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Crédito já foi validado")
    registrar_na_cadeia(db, "VALIDACAO", validacao.id, validacao.hash_registro)
    db.commit()
    db.refresh(validacao)
    return validacao


@router.post("/{credito_id}/oferta", response_model=CreditoOut)
def ofertar(
    credito_id: int,
    dados: CreditoOferta,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(exigir_perfis(Perfil.VENDEDOR, Perfil.ADMIN)),
):
    """Coloca um crédito validado à venda no mercado."""
    credito = obter_credito(db, credito_id, bloquear=True)
    if credito.proprietario_id != usuario.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Apenas o proprietário pode ofertar o crédito")
    if credito.status != StatusCredito.VALIDADO.value:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Somente créditos validados e não vendidos podem ser ofertados")
    credito.preco_tonelada = dados.preco_tonelada
    credito.a_venda = True
    db.commit()
    return obter_credito(db, credito.id)


@router.delete("/{credito_id}/oferta", response_model=CreditoOut)
def retirar_oferta(
    credito_id: int,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(exigir_perfis(Perfil.VENDEDOR, Perfil.ADMIN)),
):
    credito = obter_credito(db, credito_id, bloquear=True)
    if credito.proprietario_id != usuario.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Apenas o proprietário pode retirar a oferta")
    if credito.status != StatusCredito.VALIDADO.value or not credito.a_venda:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Crédito não está à venda")
    credito.a_venda = False
    db.commit()
    return obter_credito(db, credito.id)
