import { api, qs } from './api'
import type { Projeto, TipoProjeto } from '../types'

export interface FiltrosProjeto {
  busca?: string
  tipo?: TipoProjeto | ''
  status?: 'ATIVO' | 'INATIVO' | ''
  meus?: boolean
}

export interface ProjetoDados {
  nome: string
  descricao: string | null
  tipo: TipoProjeto
  localizacao: string
  metodologia: string | null
  area_hectares: string | null
}

export const projetosService = {
  listar: (f: FiltrosProjeto = {}) =>
    api.get<Projeto[]>(`/projetos${qs({ busca: f.busca, tipo: f.tipo, status: f.status, meus: f.meus || undefined })}`),
  obter: (id: number) => api.get<Projeto>(`/projetos/${id}`),
  criar: (dados: ProjetoDados) => api.post<Projeto>('/projetos', dados),
  atualizar: (id: number, dados: Partial<ProjetoDados> & { status?: 'ATIVO' | 'INATIVO' }) => api.patch<Projeto>(`/projetos/${id}`, dados),
  inativar: (id: number) => api.del<void>(`/projetos/${id}`),
  reativar: (id: number) => api.patch<Projeto>(`/projetos/${id}`, { status: 'ATIVO' }),
}
