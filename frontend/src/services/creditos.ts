import { api, qs } from './api'
import type { Credito, StatusCredito, Validacao } from '../types'

export interface FiltrosCredito {
  status?: StatusCredito | ''
  projeto_id?: number
  a_venda?: boolean
  meus?: boolean
}

export const creditosService = {
  listar: (f: FiltrosCredito = {}) =>
    api.get<Credito[]>(`/creditos${qs({ status: f.status, projeto_id: f.projeto_id, a_venda: f.a_venda, meus: f.meus || undefined })}`),
  obter: (id: number) => api.get<Credito>(`/creditos/${id}`),
  obterValidacao: (id: number) => api.get<Validacao>(`/creditos/${id}/validacao`),
  gerar: (dados: { projeto_id: number; ano_referencia: number; toneladas_co2: string }) => api.post<Credito>('/creditos', dados),
  validar: (id: number, resultado: 'APROVADO' | 'REJEITADO', parecer: string | null) =>
    api.post<Validacao>(`/creditos/${id}/validar`, { resultado, parecer }),
  ofertar: (id: number, preco_tonelada: string) => api.post<Credito>(`/creditos/${id}/oferta`, { preco_tonelada }),
  retirarOferta: (id: number) => api.del<Credito>(`/creditos/${id}/oferta`),
}
