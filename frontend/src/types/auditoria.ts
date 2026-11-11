import type { UsuarioResumo } from './usuarios'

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

export type EntidadeAuditavel = 'CREDITO' | 'VALIDACAO' | 'TRANSACAO'
