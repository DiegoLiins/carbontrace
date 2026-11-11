import type { ProjetoResumo } from './projetos'
import type { UsuarioResumo } from './usuarios'

export type StatusCredito = 'PENDENTE' | 'VALIDADO' | 'REJEITADO' | 'VENDIDO'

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
