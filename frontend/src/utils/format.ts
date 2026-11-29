import type { Perfil } from '../types'

const nf = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const nf4 = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 4 })
const cf = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' })

export const toneladas = (v: string | number | null | undefined) => `${nf4.format(Number(v ?? 0))} tCO₂e`
export const numero = (v: string | number | null | undefined) => nf.format(Number(v ?? 0))
export const inteiro = (v: number) => v.toLocaleString('pt-BR')
export const moeda = (v: string | number | null | undefined) => cf.format(Number(v ?? 0))
const comZ = (v: string) => (v.length > 10 && !v.endsWith('Z') ? `${v}Z` : v)
export const dataHora = (v?: string | null) => (v ? new Date(comZ(v)).toLocaleString('pt-BR') : '—')
export const data = (v?: string | null) => (v ? (v.length === 10 ? v.split('-').reverse().join('/') : new Date(comZ(v)).toLocaleDateString('pt-BR')) : '—')
export const hashCurto = (h: string) => `${h.slice(0, 10)}…${h.slice(-6)}`
export const hoje = () => new Date().toISOString().slice(0, 10)

export const TIPOS_PROJETO: Record<string, string> = {
  REFLORESTAMENTO: 'Reflorestamento',
  ENERGIA_RENOVAVEL: 'Energia renovável',
  EFICIENCIA_ENERGETICA: 'Eficiência energética',
  CONSERVACAO_FLORESTAL: 'Conservação florestal',
  AGRICULTURA: 'Agricultura',
  RESIDUOS: 'Gestão de resíduos',
  OUTRO: 'Outro',
}
export const tipoProjeto = (t?: string | null) => (t ? TIPOS_PROJETO[t] ?? t : 'Não informado')

export const PERFIS: Record<Perfil, string> = {
  ADMINISTRADOR: 'Administrador',
  VENDEDOR: 'Vendedor',
  COMPRADOR: 'Comprador',
  AUDITOR: 'Auditor',
  CERTIFICADORA: 'Certificadora',
}

/** Rótulos legíveis dos status gravados no banco. */
export const STATUS: Record<string, string> = {
  EM_ANALISE: 'Em análise', AGUARDANDO_CERTIFICACAO: 'Aguardando certificação', APROVADO: 'Aprovado', REJEITADO: 'Rejeitado',
  SUSPENSO: 'Suspenso', EM_ANDAMENTO: 'Em andamento', CONCLUIDO: 'Concluído', REPROVADO: 'Reprovado', ATIVO: 'Ativo',
  DISPONIVEL: 'Disponível', RESERVADO: 'Reservado', VENDIDO: 'Vendido', CANCELADO: 'Cancelado', ATIVA: 'Ativa', ENCERRADA: 'Encerrada',
  CANCELADA: 'Cancelada', PENDENTE: 'Pendente', CONCLUIDA: 'Concluída', INATIVA: 'Inativa', SUSPENSA: 'Suspensa',
  APROVADA: 'Aprovada', REPROVADA: 'Reprovada', COMPRA_VENDA: 'Compra e venda', TRANSFERENCIA: 'Transferência',
  APROVACAO_PROJETO: 'Aprovação do projeto', PENDENTE_VALIDACAO: 'Aguardando validação', MONITORAMENTO: 'Monitoramento', EMISSAO: 'Emissão', REDUCAO: 'Redução', REMOCAO: 'Remoção',
  VALIDADO: 'Validado', VALIDACAO_APROVADA: 'Validação aprovada', VALIDACAO_REPROVADA: 'Validação reprovada',
  ANUNCIO: 'Anúncio', ANUNCIO_CANCELADO: 'Anúncio retirado', CANCELAMENTO: 'Cancelamento',
}
export const status = (s: string) => STATUS[s] ?? s
