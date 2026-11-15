from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth.deps import exigir_perfis, usuario_atual
from app.core.database import get_db
from app.models import Perfil, StatusProjeto, Usuario
from app.schemas import (
    CreditoOut, DecisaoMonitoramento, DecisaoProjeto, EventoProjetoOut, EvidenciaCriacao, EvidenciaOut,
    MonitoramentoCriacao, UsuarioResumo,
    MonitoramentoOut, ProjetoAtualizacao, ProjetoCriacao, ProjetoOut, RegistroEmissaoCriacao, SituacaoProjeto,
)
from app.services import projetos as svc

router = APIRouter(tags=["Projetos e monitoramentos"])
gestores = exigir_perfis(Perfil.ADMINISTRADOR, Perfil.VENDEDOR)
certificadora = exigir_perfis(Perfil.CERTIFICADORA)


class DecisaoMonitoramentoOut(BaseModel):
    monitoramento: MonitoramentoOut
    credito: CreditoOut | None = None


@router.get("/projetos", response_model=list[ProjetoOut], summary="Listar projetos")
def listar(meus: bool = False, status_projeto: StatusProjeto | None = Query(default=None, alias="status"),
           busca: str | None = Query(default=None, max_length=100),
           db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.listar(db, usuario, meus, status_projeto.value if status_projeto else None, busca)


@router.post("/projetos", response_model=ProjetoOut, status_code=status.HTTP_201_CREATED, summary="Cadastrar projeto (Vendedor)")
def criar(dados: ProjetoCriacao, db: Session = Depends(get_db), usuario: Usuario = Depends(exigir_perfis(Perfil.VENDEDOR))):
    return svc.criar(db, dados, usuario)


@router.get("/projetos/{id_projeto}", response_model=ProjetoOut, summary="Detalhar projeto")
def detalhar(id_projeto: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.obter_visivel(db, id_projeto, usuario)


@router.get("/projetos/{id_projeto}/historico", response_model=list[EventoProjetoOut],
            summary="Linha do tempo do projeto (a partir do log de auditoria)")
def historico(id_projeto: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.historico(db, id_projeto, usuario)


@router.get("/projetos/{id_projeto}/responsaveis", response_model=list[UsuarioResumo],
            summary="Vendedores ativos da empresa que podem ser responsáveis")
def responsaveis(id_projeto: int, db: Session = Depends(get_db), usuario: Usuario = Depends(gestores)):
    return svc.listar_responsaveis(db, id_projeto, usuario)


@router.patch("/projetos/{id_projeto}", response_model=ProjetoOut, summary="Editar projeto (empresa responsável)")
def atualizar(id_projeto: int, dados: ProjetoAtualizacao, db: Session = Depends(get_db), usuario: Usuario = Depends(gestores)):
    return svc.atualizar(db, id_projeto, dados.model_dump(exclude_unset=True), usuario)


@router.post("/projetos/{id_projeto}/enviar", response_model=ProjetoOut, summary="Enviar projeto para a certificadora")
def enviar(id_projeto: int, db: Session = Depends(get_db), usuario: Usuario = Depends(gestores)):
    return svc.enviar_para_certificacao(db, id_projeto, usuario)


@router.post("/projetos/{id_projeto}/certificacao", response_model=ProjetoOut, summary="Aprovar ou rejeitar projeto (Certificadora)")
def certificar(id_projeto: int, dados: DecisaoProjeto, db: Session = Depends(get_db), usuario: Usuario = Depends(certificadora)):
    return svc.decidir(db, id_projeto, dados, usuario)


@router.post("/projetos/{id_projeto}/situacao", response_model=ProjetoOut, summary="Suspender ou reativar projeto (Administrador)")
def situacao(id_projeto: int, dados: SituacaoProjeto, db: Session = Depends(get_db),
             admin: Usuario = Depends(exigir_perfis(Perfil.ADMINISTRADOR))):
    return svc.alterar_situacao(db, id_projeto, dados.status, admin)


@router.get("/projetos/{id_projeto}/monitoramentos", response_model=list[MonitoramentoOut], summary="Monitoramentos do projeto")
def listar_monitoramentos(id_projeto: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.listar_monitoramentos(db, id_projeto, usuario)


@router.post("/projetos/{id_projeto}/monitoramentos", response_model=MonitoramentoOut, status_code=status.HTTP_201_CREATED,
             summary="Registrar monitoramento")
def criar_monitoramento(id_projeto: int, dados: MonitoramentoCriacao, db: Session = Depends(get_db), usuario: Usuario = Depends(gestores)):
    return svc.criar_monitoramento(db, id_projeto, dados, usuario)


@router.get("/monitoramentos/para-certificar", response_model=list[MonitoramentoOut], summary="Monitoramentos aguardando a certificadora")
def para_certificar(db: Session = Depends(get_db), usuario: Usuario = Depends(certificadora)):
    return svc.listar_monitoramentos_para_certificar(db, usuario)


@router.post("/monitoramentos/{id_monitoramento}/registros", response_model=MonitoramentoOut, status_code=status.HTTP_201_CREATED,
             summary="Adicionar registro de emissão/redução/remoção")
def adicionar_registro(id_monitoramento: int, dados: RegistroEmissaoCriacao, db: Session = Depends(get_db),
                       usuario: Usuario = Depends(gestores)):
    return svc.adicionar_registro(db, id_monitoramento, dados, usuario)


@router.post("/monitoramentos/{id_monitoramento}/concluir", response_model=MonitoramentoOut, summary="Concluir e enviar à certificadora")
def concluir(id_monitoramento: int, db: Session = Depends(get_db), usuario: Usuario = Depends(gestores)):
    return svc.concluir_monitoramento(db, id_monitoramento, usuario)


@router.post("/monitoramentos/{id_monitoramento}/decisao", response_model=DecisaoMonitoramentoOut,
             summary="Aprovar (emite crédito) ou reprovar monitoramento (Certificadora)")
def decidir_monitoramento(id_monitoramento: int, dados: DecisaoMonitoramento, db: Session = Depends(get_db),
                          usuario: Usuario = Depends(certificadora)):
    mon, credito = svc.decidir_monitoramento(db, id_monitoramento, dados, usuario)
    return {"monitoramento": mon, "credito": credito}


@router.get("/projetos/{id_projeto}/evidencias", response_model=list[EvidenciaOut], summary="Evidências do projeto")
def listar_evidencias(id_projeto: int, db: Session = Depends(get_db), usuario: Usuario = Depends(usuario_atual)):
    return svc.listar_evidencias(db, id_projeto, usuario)


@router.post("/projetos/{id_projeto}/evidencias", response_model=EvidenciaOut, status_code=status.HTTP_201_CREATED,
             summary="Adicionar evidência (link)")
def adicionar_evidencia(id_projeto: int, dados: EvidenciaCriacao, db: Session = Depends(get_db), usuario: Usuario = Depends(gestores)):
    return svc.adicionar_evidencia(db, id_projeto, dados, usuario)
