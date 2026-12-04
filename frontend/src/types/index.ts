/** Tipos espelhando os contratos da API (schema oficial do banco + ajustes autorizados). */

export type Perfil = 'ADMINISTRADOR' | 'VENDEDOR' | 'COMPRADOR' | 'AUDITOR' | 'CERTIFICADORA'
export type StatusEmpresa = 'PENDENTE' | 'ATIVA' | 'INATIVA'
export type StatusProjeto = 'EM_ANALISE' | 'AGUARDANDO_CERTIFICACAO' | 'APROVADO' | 'REJEITADO' | 'SUSPENSO'
export type StatusMonitoramento = 'EM_ANDAMENTO' | 'CONCLUIDO' | 'APROVADO' | 'REPROVADO'
export type TipoRegistro = 'EMISSAO' | 'REDUCAO' | 'REMOCAO'
export type StatusCredito = 'DISPONIVEL' | 'RESERVADO' | 'VENDIDO' | 'CANCELADO'
export type StatusOferta = 'ATIVA' | 'ENCERRADA' | 'CANCELADA'
export type StatusTransacao = 'PENDENTE' | 'CONCLUIDA' | 'CANCELADA'
export type Decimal = string

export interface EmpresaResumo { id_empresa: number; razao_social: string; nome_fantasia: string | null; status: StatusEmpresa }
export interface Empresa extends EmpresaResumo { cnpj: string; email: string | null; data_cadastro: string | null }
export interface CertificadoraResumo { id_certificadora: number; nome: string; status: string }
export interface Certificadora extends CertificadoraResumo {
  cnpj: string; licenca: string | null; email: string | null; site: string | null; pais: string; data_cadastro: string | null
}
export interface Metodologia { id_metodologia: number; nome: string; versao: string; descricao: string | null; ativo: boolean }

export interface UsuarioResumo { id_usuario: number; nome: string; perfil: Perfil }
export interface Usuario extends UsuarioResumo {
  cpf: string; email: string; ativo: boolean; criado_em: string | null
  id_empresa: number | null; id_certificadora: number | null
  empresa: EmpresaResumo | null; certificadora: CertificadoraResumo | null
}

export interface ProjetoResumo {
  id_projeto: number; nome: string; tipo: string | null; status: StatusProjeto; id_empresa: number; empresa: EmpresaResumo
  localizacao?: string | null; certificadora?: CertificadoraResumo | null
}
export interface Projeto extends ProjetoResumo {
  descricao: string | null; localizacao: string | null; area_hectares: Decimal | null
  data_inicio: string | null; data_termino_prevista: string | null; data_termino_real: string | null; criado_em: string | null
  id_certificadora: number | null; certificadora: CertificadoraResumo | null; responsavel: UsuarioResumo; metodologias: Metodologia[]
}
export interface ProjetoEntrada {
  nome: string; descricao?: string | null; tipo?: string | null; localizacao?: string | null; area_hectares?: string | null
  data_inicio?: string | null; data_termino_prevista?: string | null; id_certificadora?: number | null; metodologias?: number[]
}
export interface RegistroEmissao { id_registro: number; tipo: TipoRegistro; quantidade_tco2e: Decimal; data_registro: string; descricao: string | null }
export interface Monitoramento {
  id_monitoramento: number; id_projeto: number; periodo_inicio: string; periodo_fim: string; descricao: string | null
  status: StatusMonitoramento; detalhamento_status: string | null; registrado_em: string | null
  registros: RegistroEmissao[]; saldo_liquido_tco2e: Decimal
}
export interface Evidencia {
  id_evidencia: number; id_projeto: number; id_monitoramento: number | null; titulo: string; descricao: string | null
  tipo: string; caminho_arquivo: string; data_envio: string
}

export interface Credito {
  id_credito: number; id_projeto: number; id_monitoramento: number | null; codigo_rastreabilidade: string
  quantidade_tco2e: Decimal; origem_emissao: 'APROVACAO_PROJETO' | 'MONITORAMENTO'; data_emissao: string; status: StatusCredito
  validacao?: 'PENDENTE' | 'APROVADO' | 'REPROVADO' | null
  situacao?: SituacaoCredito | null
  projeto: ProjetoResumo
}
export type SituacaoCredito = 'PENDENTE_VALIDACAO' | 'VALIDADO' | 'REPROVADO' | 'CANCELADO'
export interface ResumoCredito {
  id_credito: number; situacao: SituacaoCredito; emitido: Decimal; disponivel: Decimal; bloqueado: Decimal
  anunciado: Decimal; na_emissora: Decimal; em_outras_empresas: Decimal; empresas_com_saldo: number
  disponivel_para_venda: boolean; integro: boolean
}
export interface Movimentacao {
  tipo: string; data_hora: string; quantidade: Decimal | null; status: string | null; descricao: string | null
  empresa_origem: { id_empresa: number; razao_social: string } | null
  empresa_destino: { id_empresa: number; razao_social: string } | null
  usuario: { id_usuario: number; nome: string; perfil: string } | null
  id_transacao: number | null; id_oferta: number | null; preco_tco2e: Decimal | null; hash: string | null
}
export interface ValidacaoCredito {
  id_log: number; acao: 'APROVAR_CREDITO' | 'REPROVAR_CREDITO'; id_registro_afetado: string | null; data_hora: string
  detalhes: { decisao: 'APROVADO' | 'REPROVADO'; justificativa: string; quantidade_tco2e: string; id_projeto: number; codigo_rastreabilidade: string } | null
  usuario: UsuarioResumo | null
}
export interface Carteira {
  id_carteira_credito: number; id_empresa: number; quantidade_disponivel: Decimal; quantidade_bloqueada: Decimal
  atualizado_em: string | null; credito: Credito
}
export interface Oferta {
  id_oferta: number; id_empresa: number; empresa: EmpresaResumo; credito: Credito; quantidade_ofertada: Decimal
  quantidade_restante: Decimal; quantidade_em_pedidos: Decimal; quantidade_livre: Decimal | null; preco_tco2e: Decimal
  status: StatusOferta; criado_em: string
}

export interface ItemTransacao { id_credito: number; quantidade: Decimal; preco_unitario: Decimal | null; credito: { id_credito: number; codigo_rastreabilidade: string; id_projeto: number; projeto: ProjetoResumo } }
export interface AuditoriaTransacao { id_auditoria: number; resultado: 'APROVADA' | 'REPROVADA' | 'PENDENTE'; parecer: string | null; data_auditoria: string; auditor: UsuarioResumo }
export interface Transacao {
  id_transacao: number; tipo: 'COMPRA_VENDA' | 'TRANSFERENCIA'; status: StatusTransacao; data_transacao: string; descricao: string | null
  id_oferta: number | null; empresa_origem: EmpresaResumo; empresa_destino: EmpresaResumo; solicitante: UsuarioResumo
  itens: ItemTransacao[]; auditorias: AuditoriaTransacao[]; quantidade_total: Decimal; valor_total: Decimal | null
}

export interface Pagina<T> { itens: T[]; total: number; pagina: number; tamanho: number }
export interface EloLedger { id_historico: number; id_transacao: number; hash_anterior: string | null; hash_atual: string; dados_registro: Record<string, unknown>; registrado_em: string }
export interface Divergencia {
  codigo: string; motivo: string; id_historico: number | null; id_transacao: number | null
  esperado: string | null; encontrado: string | null; campos: string[]
}
export interface EventoLedger {
  id_historico: number; id_transacao: number; tipo: string | null; id_usuario: number | null; id_auditor: number | null
  data_transacao: string | null; registrado_em: string; hash_anterior: string | null; hash_atual: string; integro: boolean; codigos: string[]
}
export interface Verificacao {
  integro: boolean; algoritmo: string; total_registros: number; registros_integros: number; transacoes_concluidas: number
  primeira_quebra: number | null; resumo: Record<string, number>; divergencias: Divergencia[]; eventos: EventoLedger[]
  executado_em: string; id_log: number | null
}
export interface AuditoriaLedger {
  id_log: number; data_hora: string; usuario: UsuarioResumo | null
  detalhes: { integro: boolean; total_registros: number; registros_integros: number; divergencias: number; primeira_quebra: number | null; registros_envolvidos?: number[]; transacoes_envolvidas?: number[] } | null
}
export interface VerificacaoTransacao { id_transacao: number; registrado: boolean; integro: boolean; hash_atual: string | null; motivos: string[]; codigos: string[] }
export interface EventoProjeto { id_log: number; acao: string; entidade: string; id_registro_afetado: string | null; detalhes: unknown; data_hora: string; usuario: UsuarioResumo | null }
export interface Log { id_log: number; id_usuario: number | null; acao: string; entidade: string; id_registro_afetado: string | null; detalhes: unknown; data_hora: string; endereco_ip: string | null }

export interface Par { creditos: number; tco2e: Decimal }
export interface Dashboard {
  projetos: { total: number; pendentes: number; aprovados: number; rejeitados: number; suspensos: number; por_status: Record<string, number> }
  creditos: { gerados: Par; validados: Par; disponiveis: Par; anunciados: Par; comercializados: Par; por_situacao: ({ situacao: SituacaoCredito } & Par)[] }
  transacoes: { total: number; por_status: Record<string, number>; por_tipo: Record<string, number>; valor_total: Decimal }
  co2_evitado_tco2e: Decimal
  evolucao_emissoes: ({ mes: string; validado_tco2e: Decimal } & Par)[]
  evolucao_transacoes: { mes: string; transacoes: number; tco2e: Decimal; valor: Decimal }[]
  por_tipo_projeto: ({ tipo: string } & Par)[]
  top_projetos: { id_projeto: number; nome: string; validado_tco2e: Decimal; comercializado_tco2e: Decimal }[]
}
export interface Agregado {
  creditos: number; gerado_tco2e: Decimal; validado_tco2e: Decimal; pendente_tco2e: Decimal; reprovado_tco2e: Decimal
  cancelado_tco2e: Decimal; comercializado_tco2e: Decimal; valor_comercializado: Decimal; transacoes: number
}
export interface LinhaRelatorio extends Agregado {
  id_projeto: number; nome: string; tipo: string | null; status: StatusProjeto; id_empresa: number; empresa: string; certificadora: string | null
}
export interface FiltrosRelatorio {
  data_inicio?: string; data_fim?: string; id_projeto?: number; tipo?: string; status_projeto?: string
  id_empresa?: number; id_certificadora?: number; origem?: string; situacao?: string
}
export interface RelatorioAmbiental {
  filtros: FiltrosRelatorio
  totais: Agregado & { co2_evitado_tco2e: Decimal }
  por_projeto: LinhaRelatorio[]
  por_mes: (Agregado & { mes: string })[]
  por_tipo: (Agregado & { tipo: string })[]
  monitoramentos: { id_projeto: number; nome: string; monitoramentos: number; emissao_tco2e: Decimal; reducao_tco2e: Decimal; remocao_tco2e: Decimal; saldo_liquido_tco2e: Decimal }[]
}

export interface ItemVerificacao { projeto: string; tipo_projeto: string | null; certificadora: string | null; codigo_rastreabilidade: string; quantidade: Decimal }
export interface VerificacaoPublica {
  hash_atual: string; hash_anterior: string | null; registrado_em: string; integro: boolean; motivos: string[]
  id_transacao: number; tipo: string; status: StatusTransacao; data_transacao: string; data_auditoria: string | null
  comprador: string; vendedor: string; quantidade_total: Decimal; itens: ItemVerificacao[]
}
export interface ResumoPainel {
  id_transacao: number; status: StatusTransacao; data_transacao: string; solicitante: string; comprador: string
  projeto: string | null; tipo_projeto: string | null; quantidade: Decimal; valor: Decimal | null
}
export interface PainelSimposio {
  empresa?: string; avaliadores: number; compras_concluidas: number; tco2e_compensadas: Decimal; valor_total: Decimal
  em_auditoria: number; anuncios_ativos: number; ultimas: ResumoPainel[]; fila: ResumoPainel[]
}
