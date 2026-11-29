"""Modelos ORM das tabelas oficiais (database/oficial/01_schema_consolidado.sql + 02_ajustes_aplicacao.sql).

Os modelos apenas mapeiam a estrutura existente; o schema é mantido pelos scripts SQL.
"""

from app.models.comum import *  # noqa: F401,F403
from app.models.comum import __all__ as _comum
from app.models.organizacoes import Certificadora, Empresa, Endereco, PerfilAcesso, Telefone, Usuario
from app.models.projetos import Evidencia, Metodologia, Monitoramento, Projeto, ProjetoMetodologia, RegistroEmissao
from app.models.creditos import CarteiraCredito, Credito, Oferta
from app.models.transacoes import AuditoriaTransacao, HistoricoLedger, ItemTransacao, LogAuditoria, Transacao

__all__ = _comum + [
    "PerfilAcesso", "Empresa", "Certificadora", "Usuario", "Endereco", "Telefone",
    "Metodologia", "ProjetoMetodologia", "Projeto", "Monitoramento", "RegistroEmissao", "Evidencia",
    "Credito", "CarteiraCredito", "Oferta",
    "Transacao", "ItemTransacao", "AuditoriaTransacao", "HistoricoLedger", "LogAuditoria",
]
