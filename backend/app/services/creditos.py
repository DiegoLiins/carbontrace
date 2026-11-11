import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.erros import AcessoNegado, Conflito, NaoEncontrado, RegraViolada
from app.core.hashing import payload_credito, payload_validacao, sha256_payload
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
from app.repositories.creditos import obter_credito
from app.services.ledger import registrar_na_cadeia


def listar(db: Session, usuario: Usuario, status: StatusCredito | None, projeto_id: int | None, a_venda: bool | None, meus: bool) -> list[Credito]:
    consulta = select(Credito).order_by(Credito.id.desc())
    if status:
        consulta = consulta.where(Credito.status == status.value)
    if projeto_id:
        consulta = consulta.where(Credito.projeto_id == projeto_id)
    if a_venda is not None:
        consulta = consulta.where(Credito.a_venda == a_venda)
    if meus:
        consulta = consulta.where(Credito.proprietario_id == usuario.id)
    return list(db.execute(consulta).unique().scalars().all())


def obter_validacao(db: Session, credito_id: int) -> Validacao:
    validacao = db.execute(select(Validacao).where(Validacao.credito_id == credito_id)).unique().scalar_one_or_none()
    if not validacao:
        raise NaoEncontrado("Crédito ainda não validado")
    return validacao


def gerar(db: Session, projeto_id: int, ano_referencia: int, toneladas_co2, usuario: Usuario) -> Credito:
    """RF03 — Registra a geração de créditos de um projeto (status inicial PENDENTE)."""
    projeto = db.get(Projeto, projeto_id)
    if not projeto:
        raise NaoEncontrado("Projeto não encontrado")
    if usuario.perfil != Perfil.ADMIN.value and projeto.proprietario_id != usuario.id:
        raise AcessoNegado("Apenas o proprietário do projeto pode gerar créditos")
    if projeto.status != StatusProjeto.ATIVO.value:
        raise RegraViolada("Projeto inativo não pode gerar créditos")

    credito = Credito(
        codigo_serial=f"CT-{projeto.id:05d}-{ano_referencia}-{uuid.uuid4().hex[:12].upper()}",
        projeto_id=projeto.id,
        ano_referencia=ano_referencia,
        toneladas_co2=toneladas_co2,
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


def validar(db: Session, credito_id: int, resultado: ResultadoValidacao, parecer: str | None, auditor: Usuario) -> Validacao:
    """RF05 — Validação (aprovação/rejeição) pelo auditor. Cada crédito é validado uma única vez."""
    credito = obter_credito(db, credito_id, bloquear=True)
    if credito.status != StatusCredito.PENDENTE.value:
        raise Conflito("Crédito já foi validado", "CREDITO_JA_VALIDADO")
    if credito.proprietario_id == auditor.id:
        raise AcessoNegado("Auditor não pode validar crédito próprio")

    validacao = Validacao(
        credito_id=credito.id,
        auditor_id=auditor.id,
        resultado=resultado.value,
        parecer=(parecer or "").strip() or None,
        criado_em=agora_utc(),
    )
    validacao.hash_registro = sha256_payload(payload_validacao(validacao))
    credito.status = StatusCredito.VALIDADO.value if resultado == ResultadoValidacao.APROVADO else StatusCredito.REJEITADO.value
    db.add(validacao)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise Conflito("Crédito já foi validado", "CREDITO_JA_VALIDADO")
    registrar_na_cadeia(db, "VALIDACAO", validacao.id, validacao.hash_registro)
    db.commit()
    db.refresh(validacao)
    return validacao


def ofertar(db: Session, credito_id: int, preco_tonelada, usuario: Usuario) -> Credito:
    """Coloca um crédito validado à venda no marketplace."""
    credito = obter_credito(db, credito_id, bloquear=True)
    if credito.proprietario_id != usuario.id:
        raise AcessoNegado("Apenas o proprietário pode ofertar o crédito")
    if credito.status != StatusCredito.VALIDADO.value:
        raise Conflito("Somente créditos validados e não vendidos podem ser ofertados", "CREDITO_NAO_OFERTAVEL")
    credito.preco_tonelada = preco_tonelada
    credito.a_venda = True
    db.commit()
    return obter_credito(db, credito.id)


def retirar_oferta(db: Session, credito_id: int, usuario: Usuario) -> Credito:
    credito = obter_credito(db, credito_id, bloquear=True)
    if credito.proprietario_id != usuario.id:
        raise AcessoNegado("Apenas o proprietário pode retirar a oferta")
    if credito.status != StatusCredito.VALIDADO.value or not credito.a_venda:
        raise Conflito("Crédito não está à venda", "CREDITO_NAO_A_VENDA")
    credito.a_venda = False
    db.commit()
    return obter_credito(db, credito.id)
