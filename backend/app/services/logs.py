"""Registro em log_auditoria (eventos relevantes da aplicação)."""

from sqlalchemy.orm import Session

from app.models import LogAuditoria, Usuario, agora_utc


def registrar_log(db: Session, usuario: Usuario | None, acao: str, entidade: str,
                  id_registro: int | str | None = None, detalhes: dict | None = None, ip: str | None = None) -> LogAuditoria:
    """Adiciona o evento à sessão; é gravado no mesmo commit da operação."""
    log = LogAuditoria(
        id_usuario=usuario.id_usuario if usuario else None,
        acao=acao,
        entidade=entidade,
        id_registro_afetado=str(id_registro) if id_registro is not None else None,
        detalhes=detalhes,
        data_hora=agora_utc(),
        endereco_ip=(ip or None) and ip[:45],
    )
    db.add(log)
    return log
