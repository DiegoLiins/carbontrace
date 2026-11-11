from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis, usuario_atual
from app.core.database import get_db
from app.models import Perfil, StatusCredito, Usuario
from app.repositories.creditos import obter_credito
from app.schemas import (
    CreditoGeracao,
    CreditoOferta,
    CreditoOut,
    ValidacaoEntrada,
    ValidacaoOut,
)
from app.services import creditos

router = APIRouter(prefix="/creditos", tags=["Créditos"])
vendedor_ou_admin = exigir_perfis(Perfil.VENDEDOR, Perfil.ADMIN)


@router.get("", response_model=list[CreditoOut], summary="Listar créditos")
def listar(
    status_credito: StatusCredito | None = Query(default=None, alias="status"),
    projeto_id: int | None = None,
    a_venda: bool | None = None,
    meus: bool = False,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(usuario_atual),
):
    return creditos.listar(db, usuario, status_credito, projeto_id, a_venda, meus)


@router.get("/{credito_id}", response_model=CreditoOut, summary="Detalhar crédito")
def detalhar(credito_id: int, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return obter_credito(db, credito_id)


@router.get("/{credito_id}/validacao", response_model=ValidacaoOut, summary="Validação do crédito")
def obter_validacao(credito_id: int, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return creditos.obter_validacao(db, credito_id)


@router.post("", response_model=CreditoOut, status_code=status.HTTP_201_CREATED, summary="Registrar geração de créditos")
def gerar(dados: CreditoGeracao, db: Session = Depends(get_db), usuario: Usuario = Depends(vendedor_ou_admin)):
    return creditos.gerar(db, dados.projeto_id, dados.ano_referencia, dados.toneladas_co2, usuario)


@router.post("/{credito_id}/validar", response_model=ValidacaoOut, status_code=status.HTTP_201_CREATED, summary="Validar crédito (Auditor)")
def validar(credito_id: int, dados: ValidacaoEntrada, db: Session = Depends(get_db), auditor: Usuario = Depends(exigir_perfis(Perfil.AUDITOR))):
    return creditos.validar(db, credito_id, dados.resultado, dados.parecer, auditor)


@router.post("/{credito_id}/oferta", response_model=CreditoOut, summary="Ofertar crédito validado")
def ofertar(credito_id: int, dados: CreditoOferta, db: Session = Depends(get_db), usuario: Usuario = Depends(vendedor_ou_admin)):
    return creditos.ofertar(db, credito_id, dados.preco_tonelada, usuario)


@router.delete("/{credito_id}/oferta", response_model=CreditoOut, summary="Retirar oferta")
def retirar_oferta(credito_id: int, db: Session = Depends(get_db), usuario: Usuario = Depends(vendedor_ou_admin)):
    return creditos.retirar_oferta(db, credito_id, usuario)
