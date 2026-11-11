export type Perfil = 'ADMIN' | 'VENDEDOR' | 'COMPRADOR' | 'AUDITOR'
export type StatusCredito = 'PENDENTE' | 'VALIDADO' | 'REJEITADO' | 'VENDIDO'
export type TipoProjeto =
  | 'REFLORESTAMENTO'
  | 'ENERGIA_RENOVAVEL'
  | 'EFICIENCIA_ENERGETICA'
  | 'CONSERVACAO_FLORESTAL'
  | 'AGRICULTURA'
  | 'RESIDUOS'
  | 'OUTRO'

export interface Usuario {
  id: number
  nome: string
  email: string
  perfil: Perfil
  ativo: boolean
  criado_em?: string
}

export interface UsuarioResumo {
  id: number
  nome: string
  perfil: Perfil
}

export interface Projeto {
  id: number
  nome: string
  descricao: string | null
  tipo: TipoProjeto
  localizacao: string
  metodologia: string | null
  area_hectares: string | null
  status: 'ATIVO' | 'INATIVO'
  proprietario: UsuarioResumo
  criado_em?: string
}

export interface ProjetoResumo {
  id: number
  nome: string
  tipo: TipoProjeto
}

export interface Credito {
  id: number
  codigo_serial: string
  ano_referencia: number
  toneladas_co2: string
  status: StatusCredito
  preco_tonelada: string | null
  a_venda: boolean
  hash_registro: string
  criado_em: string
  projeto: ProjetoResumo
  proprietario: UsuarioResumo
}

export interface Validacao {
  id: number
  credito_id: number
  resultado: 'APROVADO' | 'REJEITADO'
  parecer: string | null
  hash_registro: string
  criado_em: string
  auditor: UsuarioResumo
}

export interface Transacao {
  id: number
  codigo: string
  credito: { id: number; codigo_serial: string; projeto: ProjetoResumo }
  vendedor: UsuarioResumo
  comprador: UsuarioResumo
  toneladas_co2: string
  preco_tonelada: string
  valor_total: string
  hash_registro: string
  criado_em: string
}

export interface Divergencia {
  registro_id: number
  entidade: string
  entidade_id: number
  motivo: string
}

export interface Auditoria {
  id: number
  total_registros: number
  registros_integros: number
  divergencias: number
  integro: boolean
  detalhes: Divergencia[] | null
  criado_em: string
  executor: UsuarioResumo
}

export interface EloCadeia {
  id: number
  entidade: string
  entidade_id: number
  hash_registro: string
  hash_anterior: string
  hash_atual: string
  criado_em: string
}

export interface Verificacao {
  entidade: string
  entidade_id: number
  hash_armazenado: string
  hash_recalculado: string
  encadeamento_ok: boolean
  integro: boolean
}

export interface RelatorioCO2 {
  total_toneladas_evitadas: string
  total_toneladas_vendidas: string
  total_creditos_validados: number
  por_projeto: {
    projeto_id: number
    projeto: string
    tipo: TipoProjeto
    creditos: number
    toneladas_validadas: string
    toneladas_vendidas: string
  }[]
  por_ano: { ano: number; toneladas_validadas: string; toneladas_vendidas: string }[]
  por_tipo: Record<TipoProjeto, string>
  gerado_em: string
}

export interface Dashboard {
  total_projetos: number
  projetos_ativos: number
  total_creditos: number
  creditos_por_status: Record<StatusCredito, number>
  toneladas_validadas: string
  toneladas_vendidas: string
  toneladas_pendentes: string
  volume_financeiro: string
  total_transacoes: number
  usuarios_por_perfil: Partial<Record<Perfil, number>>
  transacoes_por_mes: { mes: string; quantidade: number; toneladas: number; valor: number }[]
  toneladas_por_tipo: { tipo: TipoProjeto; toneladas: number }[]
  ultimas_transacoes: Transacao[]
  ultima_auditoria: Auditoria | null
}
