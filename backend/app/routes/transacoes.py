from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis, ip_cliente, usuario_atual
from app.core.database import get_db
from app.models import Perfil, StatusTransacao, Usuario
from app.schemas import AuditoriaEntrada, CompraEntrada, TransacaoOut, TransferenciaEntrada
from app.services import transacoes as svc

router = APIRouter(prefix="/transacoes", tags=["Transações"])
empresas = exigir_perfis(Perfil.VENDEDOR, Perfil.COMPRADOR)


@router.get("", response_model=list[TransacaoOut], summary="Listar transações (empresa vê só as suas)")
def listar(status_transacao: StatusTransacao | None = Query(default=None, alias="status"),
           papel: Literal["compras", "vendas"] | None = None,
           db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.listar(db, usuario, status_transacao.value if status_transacao else None, papel)


@router.get("/{id_transacao}", response_model=TransacaoOut, summary="Detalhar transação")
def detalhar(id_transacao: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    t = svc.obter_transacao(db, id_transacao)
    svc.garantir_acesso(t, usuario)
    return t


@router.post("/compras", response_model=TransacaoOut, status_code=status.HTTP_201_CREATED,
             summary="Solicitar compra de um anúncio (fica PENDENTE até a auditoria)")
def comprar(dados: CompraEntrada, request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(empresas)):
    return svc.comprar(db, dados, usuario, ip_cliente(request))


@router.post("/transferencias", response_model=TransacaoOut, status_code=status.HTTP_201_CREATED,
             summary="Solicitar transferência para outra empresa (PENDENTE até a auditoria)")
def transferir(dados: TransferenciaEntrada, request: Request, db: Session = Depends(get_db), usuario: Usuario = Depends(empresas)):
    return svc.transferir(db, dados, usuario, ip_cliente(request))


@router.post("/{id_transacao}/cancelar", response_model=TransacaoOut, summary="Cancelar solicitação pendente")
def cancelar(id_transacao: int, db: Session = Depends(get_db),
             usuario: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR, Perfil.VENDEDOR, Perfil.COMPRADOR))):
    return svc.cancelar(db, id_transacao, usuario)


@router.post("/{id_transacao}/auditoria", response_model=TransacaoOut,
             summary="Aprovar (conclui e move o saldo) ou reprovar (cancela) — Auditor")
def auditar(id_transacao: int, dados: AuditoriaEntrada, request: Request, db: Session = Depends(get_db),
            auditor: Usuario = Depends(exigir_perfis(Perfil.AUDITOR))):
    return svc.auditar(db, id_transacao, dados, auditor, ip_cliente(request))
