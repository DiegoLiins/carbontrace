import { api, qs } from './api'
import type { Dashboard, RelatorioCO2, TipoProjeto } from '../types'

export interface FiltrosRelatorio {
  ano_inicio?: string
  ano_fim?: string
  tipo?: TipoProjeto | ''
  projeto_id?: number
  meus?: boolean
}

const consulta = (f: FiltrosRelatorio) =>
  qs({ ano_inicio: f.ano_inicio, ano_fim: f.ano_fim, tipo: f.tipo, projeto_id: f.projeto_id, meus: f.meus || undefined })

export const relatoriosService = {
  co2: (f: FiltrosRelatorio = {}) => api.get<RelatorioCO2>(`/relatorios/co2${consulta(f)}`),
  exportarCsv: (f: FiltrosRelatorio = {}) => api.download(`/relatorios/co2.csv${consulta(f)}`, 'relatorio-co2.csv'),
  dashboard: () => api.get<Dashboard>('/dashboard'),
}
