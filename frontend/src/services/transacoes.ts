import { api } from './api'
import type { Transacao } from '../types'

export const transacoesService = {
  listar: () => api.get<Transacao[]>('/transacoes'),
  obter: (id: number) => api.get<Transacao>(`/transacoes/${id}`),
  /** O preço confirmado pelo comprador é conferido no backend; se a oferta mudou, a compra é recusada (409). */
  comprar: (credito_id: number, preco_tonelada: string | null) => api.post<Transacao>('/transacoes', { credito_id, preco_tonelada }),
}
