from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis, usuario_atual
from app.core.database import get_db
from app.core.erros import AcessoNegado
from app.models import OrigemCredito, Perfil, StatusCredito, Usuario
from app.schemas import CarteiraOut, CreditoOut, MovimentacaoOut, OfertaCriacao, OfertaOut, ResumoCreditoOut
from app.services import creditos as svc
from app.services import movimentacoes, validacao
from app.services.usuarios import exigir_empresa_ativa

router = APIRouter(tags=["Créditos, carteira e ofertas"])
empresas = exigir_perfis(Perfil.VENDEDOR, Perfil.COMPRADOR)


@router.get("/creditos", response_model=list[CreditoOut], summary="Listar créditos emitidos")
def listar(id_projeto: int | None = None, status_credito: StatusCredito | None = Query(default=None, alias="status"),
           origem: OrigemCredito | None = None,
           situacao: Literal["PENDENTE_VALIDACAO", "VALIDADO", "REPROVADO", "CANCELADO"] | None = None,
           disponiveis: bool = Query(default=False, description="Só validados, não cancelados e com saldo livre"),
           db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return validacao.anotar(db, svc.listar(db, id_projeto, status_credito.value if status_credito else None,
                                           origem.value if origem else None, situacao, disponiveis))


@router.get("/creditos/{id_credito}", response_model=CreditoOut, summary="Detalhar crédito")
def detalhar(id_credito: int, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return validacao.anotar(db, [svc.obter_credito(db, id_credito)])[0]


@router.get("/creditos/{id_credito}/resumo", response_model=ResumoCreditoOut, summary="Quantidades do crédito: emitido, disponível, bloqueado, anunciado")
def resumo(id_credito: int, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return movimentacoes.resumo(db, id_credito)


@router.get("/creditos/{id_credito}/movimentacoes", response_model=list[MovimentacaoOut], summary="Histórico de movimentações do crédito")
def historico_movimentacoes(id_credito: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return movimentacoes.listar(db, id_credito, usuario)


@router.get("/creditos/{id_credito}/carteiras", response_model=list[CarteiraOut], summary="Saldos do crédito por empresa (Administrador e Auditor)")
def carteiras_do_credito(id_credito: int, db: Session = Depends(get_db),
                         _: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR, Perfil.AUDITOR))):
    return svc.carteiras_do_credito(db, id_credito)


@router.post("/creditos/{id_credito}/cancelar", response_model=CreditoOut, summary="Cancelar crédito (Administrador)")
def cancelar(id_credito: int, db: Session = Depends(get_db), admin: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR))):
    return validacao.anotar(db, [svc.cancelar(db, id_credito, admin)])[0]


@router.get("/carteira", response_model=list[CarteiraOut], summary="Carteira da minha empresa")
def minha_carteira(db: Session = Depends(get_db), usuario: Usuario = Depends(empresas)):
    if usuario.id_empresa is None:
        raise AcessoNegado("Usuário sem empresa vinculada")
    return svc.carteira(db, usuario.id_empresa)


@router.get("/empresas/{id_empresa}/carteira", response_model=list[CarteiraOut], summary="Carteira de uma empresa (Administrador e Auditor)")
def carteira_empresa(id_empresa: int, db: Session = Depends(get_db),
                     _: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR, Perfil.AUDITOR))):
    return svc.carteira(db, id_empresa)


@router.get("/ofertas", response_model=list[OfertaOut], summary="Marketplace: anúncios ativos")
def listar_ofertas(id_credito: int | None = None, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return svc.listar_ofertas(db, True, None, id_credito)


@router.get("/ofertas/minhas", response_model=list[OfertaOut], summary="Anúncios da minha empresa (todos os status)")
def minhas_ofertas(db: Session = Depends(get_db), usuario: Usuario = Depends(empresas)):
    if usuario.id_empresa is None:
        raise AcessoNegado("Usuário sem empresa vinculada")
    return svc.listar_ofertas(db, False, usuario.id_empresa)


@router.post("/ofertas", response_model=OfertaOut, status_code=status.HTTP_201_CREATED, summary="Anunciar parte do saldo (Vendedor)")
def criar_oferta(dados: OfertaCriacao, db: Session = Depends(get_db), usuario: Usuario = Depends(exigir_perfis(Perfil.VENDEDOR))):
    exigir_empresa_ativa(usuario)
    return svc.criar_oferta(db, dados, usuario)


@router.post("/ofertas/{id_oferta}/cancelar", response_model=OfertaOut, summary="Cancelar anúncio")
def cancelar_oferta(id_oferta: int, db: Session = Depends(get_db),
                    usuario: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR, Perfil.VENDEDOR))):
    return svc.cancelar_oferta(db, id_oferta, usuario)
