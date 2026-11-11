import type { UsuarioResumo } from './usuarios'

export type TipoProjeto =
  | 'REFLORESTAMENTO'
  | 'ENERGIA_RENOVAVEL'
  | 'EFICIENCIA_ENERGETICA'
  | 'CONSERVACAO_FLORESTAL'
  | 'AGRICULTURA'
  | 'RESIDUOS'
  | 'OUTRO'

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
