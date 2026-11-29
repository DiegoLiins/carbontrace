"""RF02/RF03 — Projetos, metodologias, monitoramentos, evidências, certificação e emissão de créditos."""

import secrets
from decimal import Decimal

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core.erros import AcessoNegado, Conflito, NaoEncontrado, RegraViolada
from app.models import (
    CarteiraCredito, Certificadora, Credito, Evidencia, LogAuditoria, Metodologia, Monitoramento, OrigemCredito, Perfil,
    Projeto,
    ProjetoMetodologia, RegistroEmissao, StatusMonitoramento, StatusProjeto, Usuario, agora_utc, hoje_utc,
)
from app.models.comum import StatusCertificadora
from app.repositories.comum import obter
from app.services.logs import registrar_log
from app.services.usuarios import exigir_empresa_ativa

EDITAVEIS = {StatusProjeto.EM_ANALISE.value, StatusProjeto.REJEITADO.value}
# Situações visíveis a qualquer perfil (o mercado mostra projetos aprovados ou suspensos).
PUBLICOS = (StatusProjeto.APROVADO.value, StatusProjeto.SUSPENSO.value)


def _eh(usuario: Usuario, *perfis: Perfil) -> bool:
    return usuario.perfil in {p.value for p in perfis}


def garantir_gestao(projeto: Projeto, usuario: Usuario) -> None:
    """Gerencia o projeto: administrador ou vendedor da empresa dona."""
    if _eh(usuario, Perfil.ADMINISTRADOR):
        return
    if _eh(usuario, Perfil.VENDEDOR) and usuario.id_empresa == projeto.id_empresa:
        return
    raise AcessoNegado("Apenas a empresa responsável pode alterar o projeto")


def garantir_certificadora(projeto: Projeto, usuario: Usuario) -> None:
    if not _eh(usuario, Perfil.CERTIFICADORA) or usuario.id_certificadora is None \
            or usuario.id_certificadora != projeto.id_certificadora:
        raise AcessoNegado("Somente a certificadora designada para o projeto pode avaliá-lo")
    if projeto.certificadora is None or projeto.certificadora.status != StatusCertificadora.ATIVA.value:
        raise AcessoNegado("Certificadora inativa não pode avaliar projetos ou monitoramentos")


def obter_projeto(db: Session, id_projeto: int, bloquear: bool = False) -> Projeto:
    return obter(db, Projeto, id_projeto, "Projeto não encontrado", bloquear)


def filtro_visibilidade(usuario: Usuario):
    """Administrador e Auditor veem tudo; os demais, os próprios projetos e os aprovados/suspensos."""
    if _eh(usuario, Perfil.ADMINISTRADOR, Perfil.AUDITOR):
        return None
    if _eh(usuario, Perfil.CERTIFICADORA):
        proprio = Projeto.id_certificadora == (usuario.id_certificadora or -1)
    else:
        proprio = Projeto.id_empresa == (usuario.id_empresa or -1)
    return or_(proprio, Projeto.status.in_(PUBLICOS))


def obter_visivel(db: Session, id_projeto: int, usuario: Usuario) -> Projeto:
    """Projeto fora da visão do usuário responde 404, sem revelar que existe."""
    consulta = select(Projeto).where(Projeto.id_projeto == id_projeto)
    filtro = filtro_visibilidade(usuario)
    if filtro is not None:
        consulta = consulta.where(filtro)
    projeto = db.execute(consulta).unique().scalar_one_or_none()
    if projeto is None:
        raise NaoEncontrado("Projeto não encontrado")
    return projeto


def _escapar_curingas(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def listar(db: Session, usuario: Usuario, meus: bool, status: str | None, busca: str | None) -> list[Projeto]:
    consulta = select(Projeto).order_by(Projeto.id_projeto.desc())
    if meus:
        if usuario.id_certificadora:
            consulta = consulta.where(Projeto.id_certificadora == usuario.id_certificadora)
        else:
            consulta = consulta.where(Projeto.id_empresa == (usuario.id_empresa or -1))
    filtro = filtro_visibilidade(usuario)
    if filtro is not None:
        consulta = consulta.where(filtro)
    if status:
        consulta = consulta.where(Projeto.status == status)
    if busca:
        termo = f"%{_escapar_curingas(busca)}%"
        consulta = consulta.where(or_(Projeto.nome.ilike(termo, escape="\\"), Projeto.tipo.ilike(termo, escape="\\")))
    return list(db.execute(consulta).unique().scalars().all())


def _validar_certificadora(db: Session, id_cert: int | None) -> None:
    if id_cert is not None:
        cert = obter(db, Certificadora, id_cert, "Certificadora não encontrada")
        if cert.status != "ATIVA":
            raise RegraViolada("Certificadora inativa")


def _definir_metodologias(db: Session, projeto: Projeto, ids: list[int]) -> None:
    ids = list(dict.fromkeys(ids))
    encontradas = db.execute(select(Metodologia).where(Metodologia.id_metodologia.in_(ids))).scalars().all() if ids else []
    if len(encontradas) != len(ids) or any(not m.ativo for m in encontradas):
        raise RegraViolada("Metodologia inexistente ou inativa")
    atuais = {pm.id_metodologia: pm for pm in projeto.metodologias}
    for id_m, pm in atuais.items():
        if id_m not in ids:
            db.delete(pm)
    for id_m in ids:
        if id_m not in atuais:
            db.add(ProjetoMetodologia(id_projeto=projeto.id_projeto, id_metodologia=id_m, data_associacao=hoje_utc()))


def _validar_responsavel(db: Session, projeto: Projeto, id_usuario: int) -> None:
    responsavel = db.get(Usuario, id_usuario)
    if responsavel is None or not responsavel.ativo or responsavel.perfil != Perfil.VENDEDOR.value \
            or responsavel.id_empresa != projeto.id_empresa:
        raise RegraViolada("O responsável deve ser um vendedor ativo da empresa do projeto", "RESPONSAVEL_INVALIDO")


def listar_responsaveis(db: Session, id_projeto: int, usuario: Usuario) -> list[Usuario]:
    projeto = obter_projeto(db, id_projeto)
    garantir_gestao(projeto, usuario)
    return [u for u in db.execute(select(Usuario).where(Usuario.id_empresa == projeto.id_empresa, Usuario.ativo.is_(True))
                                  .order_by(Usuario.nome)).unique().scalars().all()
            if u.perfil == Perfil.VENDEDOR.value]


def criar(db: Session, dados, usuario: Usuario) -> Projeto:
    empresa = exigir_empresa_ativa(usuario)
    _validar_certificadora(db, dados.id_certificadora)
    campos = dados.model_dump(exclude={"metodologias"})
    projeto = Projeto(**campos, id_empresa=empresa.id_empresa, id_usuario_responsavel=usuario.id_usuario,
                      status=StatusProjeto.EM_ANALISE.value, criado_em=agora_utc())
    db.add(projeto)
    db.flush()
    _definir_metodologias(db, projeto, dados.metodologias or [])
    registrar_log(db, usuario, "CRIAR_PROJETO", "projeto", projeto.id_projeto)
    db.commit()
    db.expire(projeto)
    return obter_projeto(db, projeto.id_projeto)


def atualizar(db: Session, id_projeto: int, alteracoes: dict, usuario: Usuario) -> Projeto:
    projeto = obter_projeto(db, id_projeto, bloquear=True)
    garantir_gestao(projeto, usuario)
    # Término real e responsável podem mudar em qualquer situação; o restante só em análise ou após rejeição.
    somente_termino = set(alteracoes) <= {"data_termino_real", "id_usuario_responsavel"}
    if projeto.status not in EDITAVEIS and not somente_termino:
        raise RegraViolada("Projeto só pode ser editado em análise ou após rejeição", "PROJETO_NAO_EDITAVEL")
    if "id_certificadora" in alteracoes:
        _validar_certificadora(db, alteracoes["id_certificadora"])
    if "id_usuario_responsavel" in alteracoes:
        _validar_responsavel(db, projeto, alteracoes["id_usuario_responsavel"])
    metodologias = alteracoes.pop("metodologias", None)
    for campo, valor in alteracoes.items():
        setattr(projeto, campo, valor)
    if metodologias is not None:
        _definir_metodologias(db, projeto, metodologias)
    registrar_log(db, usuario, "ATUALIZAR_PROJETO", "projeto", id_projeto)
    db.commit()
    db.expire(projeto)
    return obter_projeto(db, id_projeto)


def enviar_para_certificacao(db: Session, id_projeto: int, usuario: Usuario) -> Projeto:
    projeto = obter_projeto(db, id_projeto, bloquear=True)
    garantir_gestao(projeto, usuario)
    if projeto.status not in EDITAVEIS:
        raise Conflito("Projeto já enviado ou avaliado", "STATUS_INVALIDO")
    if projeto.id_certificadora is None or not projeto.metodologias:
        raise RegraViolada("Informe a certificadora e ao menos uma metodologia antes de enviar")
    projeto.status = StatusProjeto.AGUARDANDO_CERTIFICACAO.value
    registrar_log(db, usuario, "ENVIAR_CERTIFICACAO", "projeto", id_projeto)
    db.commit()
    return obter_projeto(db, id_projeto)


def _emitir_credito(db: Session, projeto: Projeto, quantidade: Decimal, monitoramento: Monitoramento | None) -> Credito:
    """O saldo nasce bloqueado e só fica disponível depois da validação do Auditor."""
    credito = Credito(
        id_projeto=projeto.id_projeto,
        id_monitoramento=monitoramento.id_monitoramento if monitoramento else None,
        codigo_rastreabilidade=f"CT-{hoje_utc():%Y}-P{projeto.id_projeto}-{secrets.token_hex(4).upper()}",
        quantidade_tco2e=quantidade,
        origem_emissao=(OrigemCredito.MONITORAMENTO if monitoramento else OrigemCredito.APROVACAO_PROJETO).value,
        data_emissao=hoje_utc(),
        status="DISPONIVEL",
    )
    db.add(credito)
    db.flush()
    db.add(CarteiraCredito(id_empresa=projeto.id_empresa, id_credito=credito.id_credito,
                           quantidade_disponivel=Decimal("0"), quantidade_bloqueada=quantidade))
    return credito


def decidir(db: Session, id_projeto: int, dados, usuario: Usuario) -> Projeto:
    """Certificadora aprova (podendo emitir créditos iniciais) ou rejeita o projeto."""
    projeto = obter_projeto(db, id_projeto, bloquear=True)
    garantir_certificadora(projeto, usuario)
    if projeto.status != StatusProjeto.AGUARDANDO_CERTIFICACAO.value:
        raise Conflito("Projeto não está aguardando certificação", "STATUS_INVALIDO")
    projeto.status = (StatusProjeto.APROVADO if dados.aprovado else StatusProjeto.REJEITADO).value
    detalhes = {"aprovado": dados.aprovado, "parecer": dados.parecer}
    if dados.aprovado and dados.quantidade_creditos:
        credito = _emitir_credito(db, projeto, dados.quantidade_creditos, None)
        detalhes["id_credito"] = credito.id_credito
    elif not dados.aprovado and dados.quantidade_creditos:
        raise RegraViolada("Créditos só podem ser emitidos na aprovação")
    registrar_log(db, usuario, "CERTIFICAR_PROJETO", "projeto", id_projeto, detalhes)
    db.commit()
    return obter_projeto(db, id_projeto)


def alterar_situacao(db: Session, id_projeto: int, status: StatusProjeto, admin: Usuario) -> Projeto:
    """Administrador suspende um projeto aprovado ou o reativa."""
    projeto = obter_projeto(db, id_projeto, bloquear=True)
    permitido = {(StatusProjeto.APROVADO.value, StatusProjeto.SUSPENSO.value),
                 (StatusProjeto.SUSPENSO.value, StatusProjeto.APROVADO.value)}
    if (projeto.status, status.value) not in permitido:
        raise RegraViolada("Transição permitida apenas entre APROVADO e SUSPENSO")
    projeto.status = status.value
    registrar_log(db, admin, "ALTERAR_SITUACAO_PROJETO", "projeto", id_projeto, {"status": status.value})
    db.commit()
    return obter_projeto(db, id_projeto)


# Monitoramentos ---------------------------------------------------------------

def listar_monitoramentos(db: Session, id_projeto: int, usuario: Usuario) -> list[Monitoramento]:
    obter_visivel(db, id_projeto, usuario)
    return list(db.execute(select(Monitoramento).where(Monitoramento.id_projeto == id_projeto)
                           .order_by(Monitoramento.periodo_inicio.desc())).scalars().all())


def listar_monitoramentos_para_certificar(db: Session, usuario: Usuario) -> list[Monitoramento]:
    return list(db.execute(
        select(Monitoramento).join(Projeto, Projeto.id_projeto == Monitoramento.id_projeto)
        .where(Monitoramento.status == StatusMonitoramento.CONCLUIDO.value,
               Projeto.id_certificadora == (usuario.id_certificadora or -1))
        .order_by(Monitoramento.id_monitoramento)
    ).scalars().all())


def obter_monitoramento(db: Session, id_mon: int, bloquear: bool = False) -> Monitoramento:
    return obter(db, Monitoramento, id_mon, "Monitoramento não encontrado", bloquear)


def criar_monitoramento(db: Session, id_projeto: int, dados, usuario: Usuario) -> Monitoramento:
    projeto = obter_projeto(db, id_projeto, bloquear=True)
    garantir_gestao(projeto, usuario)
    if projeto.status != StatusProjeto.APROVADO.value:
        raise RegraViolada("Monitoramentos só podem ser registrados em projetos aprovados")
    sobreposto = db.scalar(select(Monitoramento.id_monitoramento).where(
        Monitoramento.id_projeto == id_projeto, Monitoramento.status != StatusMonitoramento.REPROVADO.value,
        Monitoramento.periodo_inicio <= dados.periodo_fim, Monitoramento.periodo_fim >= dados.periodo_inicio).limit(1))
    if sobreposto:
        raise Conflito("Já existe monitoramento para um período sobreposto", "PERIODO_SOBREPOSTO")
    mon = Monitoramento(id_projeto=id_projeto, **dados.model_dump(), status=StatusMonitoramento.EM_ANDAMENTO.value,
                        registrado_em=agora_utc())
    db.add(mon)
    db.flush()
    registrar_log(db, usuario, "CRIAR_MONITORAMENTO", "monitoramento", mon.id_monitoramento)
    db.commit()
    return obter_monitoramento(db, mon.id_monitoramento)


def adicionar_registro(db: Session, id_mon: int, dados, usuario: Usuario) -> Monitoramento:
    mon = obter_monitoramento(db, id_mon, bloquear=True)
    garantir_gestao(obter_projeto(db, mon.id_projeto), usuario)
    if mon.status != StatusMonitoramento.EM_ANDAMENTO.value:
        raise RegraViolada("Registros só podem ser adicionados a monitoramentos em andamento")
    if not (mon.periodo_inicio <= dados.data_registro <= mon.periodo_fim):
        raise RegraViolada("A data do registro deve estar dentro do período do monitoramento")
    db.add(RegistroEmissao(id_monitoramento=id_mon, **dados.model_dump()))
    db.commit()
    db.expire(mon)
    return obter_monitoramento(db, id_mon)


def concluir_monitoramento(db: Session, id_mon: int, usuario: Usuario) -> Monitoramento:
    mon = obter_monitoramento(db, id_mon, bloquear=True)
    garantir_gestao(obter_projeto(db, mon.id_projeto), usuario)
    if mon.status != StatusMonitoramento.EM_ANDAMENTO.value:
        raise Conflito("Monitoramento não está em andamento", "STATUS_INVALIDO")
    if not mon.registros:
        raise RegraViolada("Inclua ao menos um registro de emissão antes de concluir")
    mon.status = StatusMonitoramento.CONCLUIDO.value
    registrar_log(db, usuario, "CONCLUIR_MONITORAMENTO", "monitoramento", id_mon)
    db.commit()
    return obter_monitoramento(db, id_mon)


def decidir_monitoramento(db: Session, id_mon: int, dados, usuario: Usuario) -> tuple[Monitoramento, Credito | None]:
    """Certificadora aprova (emitindo créditos pelo saldo líquido) ou reprova o monitoramento."""
    mon = obter_monitoramento(db, id_mon, bloquear=True)
    projeto = obter_projeto(db, mon.id_projeto)
    garantir_certificadora(projeto, usuario)
    if mon.status != StatusMonitoramento.CONCLUIDO.value:
        raise Conflito("Monitoramento não está concluído", "STATUS_INVALIDO")
    credito = None
    mon.status = (StatusMonitoramento.APROVADO if dados.aprovado else StatusMonitoramento.REPROVADO).value
    mon.detalhamento_status = dados.detalhamento
    if dados.aprovado:
        if projeto.status != StatusProjeto.APROVADO.value:
            raise RegraViolada("O projeto precisa estar aprovado para emitir créditos")
        saldo = mon.saldo_liquido_tco2e
        if saldo > 0:
            credito = _emitir_credito(db, projeto, saldo, mon)
    registrar_log(db, usuario, "CERTIFICAR_MONITORAMENTO", "monitoramento", id_mon,
                  {"aprovado": dados.aprovado, "id_credito": credito.id_credito if credito else None})
    db.commit()
    return obter_monitoramento(db, id_mon), credito


# Evidências ------------------------------------------------------------------

def listar_evidencias(db: Session, id_projeto: int, usuario: Usuario) -> list[Evidencia]:
    obter_visivel(db, id_projeto, usuario)
    return list(db.execute(select(Evidencia).where(Evidencia.id_projeto == id_projeto)
                           .order_by(Evidencia.id_evidencia.desc())).scalars().all())


def adicionar_evidencia(db: Session, id_projeto: int, dados, usuario: Usuario) -> Evidencia:
    projeto = obter_projeto(db, id_projeto)
    garantir_gestao(projeto, usuario)
    if dados.id_monitoramento is not None:
        mon = db.get(Monitoramento, dados.id_monitoramento)
        if mon is None or mon.id_projeto != id_projeto:
            raise NaoEncontrado("Monitoramento não encontrado neste projeto")
    ev = Evidencia(id_projeto=id_projeto, **dados.model_dump(), data_envio=agora_utc())
    db.add(ev)
    db.flush()
    registrar_log(db, usuario, "ADICIONAR_EVIDENCIA", "evidencia", ev.id_evidencia)
    db.commit()
    db.refresh(ev)
    return ev


# Histórico ------------------------------------------------------------------

def historico(db: Session, id_projeto: int, usuario: Usuario) -> list[LogAuditoria]:
    """Linha do tempo montada a partir de log_auditoria (o banco não tem tabela de histórico de situação)."""
    obter_visivel(db, id_projeto, usuario)
    mons = [str(i) for i in db.scalars(select(Monitoramento.id_monitoramento).where(Monitoramento.id_projeto == id_projeto))]
    evids = [str(i) for i in db.scalars(select(Evidencia.id_evidencia).where(Evidencia.id_projeto == id_projeto))]
    condicoes = [and_(LogAuditoria.entidade == "projeto", LogAuditoria.id_registro_afetado == str(id_projeto))]
    if mons:
        condicoes.append(and_(LogAuditoria.entidade == "monitoramento", LogAuditoria.id_registro_afetado.in_(mons)))
    if evids:
        condicoes.append(and_(LogAuditoria.entidade == "evidencia", LogAuditoria.id_registro_afetado.in_(evids)))
    return list(db.execute(select(LogAuditoria).where(or_(*condicoes))
                           .order_by(LogAuditoria.id_log)).unique().scalars().all())
