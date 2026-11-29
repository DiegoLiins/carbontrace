from typing import Literal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis, usuario_atual
from app.core.database import get_db
from app.models import Perfil, StatusEmpresa, Usuario
from app.schemas import (
    CertificadoraAtualizacao, CertificadoraCriacao, CertificadoraOut, EmpresaAtualizacao, EmpresaCriacao, EmpresaOut,
    EnderecoEntrada, EnderecoOut, MetodologiaAtualizacao, MetodologiaCriacao, MetodologiaOut, TelefoneEntrada,
    TelefoneOut,
)
from app.services import organizacoes as svc

router = APIRouter(tags=["Organizações"])
somente_admin = exigir_perfis(Perfil.ADMINISTRADOR)
Dono = Literal["empresas", "certificadoras"]


class ContatosOut(BaseModel):
    enderecos: list[EnderecoOut]
    telefones: list[TelefoneOut]


@router.get("/empresas", response_model=list[EmpresaOut], summary="Listar empresas (Administrador e Auditor)")
def listar_empresas(status_empresa: StatusEmpresa | None = None, db: Session = Depends(get_db),
                    _: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR, Perfil.AUDITOR))):
    return svc.listar_empresas(db, status_empresa.value if status_empresa else None)


@router.get("/empresas/ativas", response_model=list[EmpresaOut], summary="Empresas ativas (destino de transferências)")
def listar_empresas_ativas(db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return svc.listar_empresas(db, "ATIVA")


@router.post("/empresas", response_model=EmpresaOut, status_code=status.HTTP_201_CREATED, summary="Cadastrar empresa (Administrador)")
def criar_empresa(dados: EmpresaCriacao, db: Session = Depends(get_db), admin: Usuario = Depends(somente_admin)):
    return svc.criar_empresa(db, dados, admin)


@router.get("/empresas/{id_empresa}", response_model=EmpresaOut, summary="Detalhar empresa")
def detalhar_empresa(id_empresa: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.obter_empresa(db, id_empresa, usuario)


@router.patch("/empresas/{id_empresa}", response_model=EmpresaOut, summary="Atualizar empresa (Administrador ou membro)")
def atualizar_empresa(id_empresa: int, dados: EmpresaAtualizacao, db: Session = Depends(get_db),
                      usuario: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR, Perfil.VENDEDOR, Perfil.COMPRADOR))):
    return svc.atualizar_empresa(db, id_empresa, dados.model_dump(exclude_unset=True), usuario)


@router.get("/certificadoras", response_model=list[CertificadoraOut], summary="Listar certificadoras")
def listar_certificadoras(ativas: bool = False, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return svc.listar_certificadoras(db, ativas)


@router.post("/certificadoras", response_model=CertificadoraOut, status_code=status.HTTP_201_CREATED, summary="Cadastrar certificadora (Administrador)")
def criar_certificadora(dados: CertificadoraCriacao, db: Session = Depends(get_db), admin: Usuario = Depends(somente_admin)):
    return svc.criar_certificadora(db, dados, admin)


@router.patch("/certificadoras/{id_certificadora}", response_model=CertificadoraOut, summary="Atualizar certificadora (Administrador)")
def atualizar_certificadora(id_certificadora: int, dados: CertificadoraAtualizacao, db: Session = Depends(get_db),
                            admin: Usuario = Depends(somente_admin)):
    return svc.atualizar_certificadora(db, id_certificadora, dados.model_dump(exclude_unset=True), admin)


@router.get("/metodologias", response_model=list[MetodologiaOut], summary="Listar metodologias")
def listar_metodologias(ativas: bool = False, db: Session = Depends(get_db), _: Usuario = Depends(usuario_atual)):
    return svc.listar_metodologias(db, ativas)


@router.post("/metodologias", response_model=MetodologiaOut, status_code=status.HTTP_201_CREATED, summary="Cadastrar metodologia (Administrador)")
def criar_metodologia(dados: MetodologiaCriacao, db: Session = Depends(get_db), admin: Usuario = Depends(somente_admin)):
    return svc.criar_metodologia(db, dados, admin)


@router.patch("/metodologias/{id_metodologia}", response_model=MetodologiaOut, summary="Atualizar metodologia (Administrador)")
def atualizar_metodologia(id_metodologia: int, dados: MetodologiaAtualizacao, db: Session = Depends(get_db),
                          admin: Usuario = Depends(somente_admin)):
    return svc.atualizar_metodologia(db, id_metodologia, dados.model_dump(exclude_unset=True), admin)


def _dono(dono: Dono) -> str:
    return "empresa" if dono == "empresas" else "certificadora"


@router.get("/{dono}/{id_dono}/contatos", response_model=ContatosOut, summary="Endereços e telefones")
def listar_contatos(dono: Dono, id_dono: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.listar_contatos(db, _dono(dono), id_dono, usuario)


@router.post("/{dono}/{id_dono}/enderecos", response_model=EnderecoOut, status_code=status.HTTP_201_CREATED, summary="Adicionar endereço")
def adicionar_endereco(dono: Dono, id_dono: int, dados: EnderecoEntrada, db: Session = Depends(get_db),
                       usuario: Usuario = Depends(usuario_atual)):
    return svc.adicionar_endereco(db, _dono(dono), id_dono, dados, usuario)


@router.post("/{dono}/{id_dono}/telefones", response_model=TelefoneOut, status_code=status.HTTP_201_CREATED, summary="Adicionar telefone")
def adicionar_telefone(dono: Dono, id_dono: int, dados: TelefoneEntrada, db: Session = Depends(get_db),
                       usuario: Usuario = Depends(usuario_atual)):
    return svc.adicionar_telefone(db, _dono(dono), id_dono, dados, usuario)
