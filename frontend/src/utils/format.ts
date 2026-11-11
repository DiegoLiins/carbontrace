import type { Perfil, StatusCredito, TipoProjeto } from '../types'

const nf = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const cf = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })

export const toneladas = (v: string | number | null | undefined) => `${nf.format(Number(v ?? 0))} tCO₂e`
export const numero = (v: string | number | null | undefined) => nf.format(Number(v ?? 0))
export const moeda = (v: string | number | null | undefined) => cf.format(Number(v ?? 0))
export const dataHora = (v?: string | null) => (v ? new Date(v.endsWith('Z') ? v : `${v}Z`).toLocaleString('pt-BR') : '—')
export const hashCurto = (h: string) => `${h.slice(0, 10)}…${h.slice(-6)}`

export const TIPOS: Record<TipoProjeto, string> = {
  REFLORESTAMENTO: 'Reflorestamento',
  ENERGIA_RENOVAVEL: 'Energia renovável',
  EFICIENCIA_ENERGETICA: 'Eficiência energética',
  CONSERVACAO_FLORESTAL: 'Conservação florestal',
  AGRICULTURA: 'Agricultura',
  RESIDUOS: 'Gestão de resíduos',
  OUTRO: 'Outro',
}

export const PERFIS: Record<Perfil, string> = {
  ADMIN: 'Administrador',
  VENDEDOR: 'Vendedor',
  COMPRADOR: 'Comprador',
  AUDITOR: 'Auditor',
}

export const STATUS_CREDITO: Record<StatusCredito, string> = {
  PENDENTE: 'Pendente',
  VALIDADO: 'Validado',
  REJEITADO: 'Rejeitado',
  VENDIDO: 'Vendido',
}

export const data = (v?: string | null) => (v ? new Date(v.endsWith('Z') ? v : `${v}Z`).toLocaleDateString('pt-BR') : '—')
export const valorTotal = (preco: string | number | null | undefined, t: string | number) => Number(preco ?? 0) * Number(t)
export const ENTIDADES: Record<string, string> = { CREDITO: 'Crédito', VALIDACAO: 'Validação', TRANSACAO: 'Transação' }
