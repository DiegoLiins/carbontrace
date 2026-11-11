import { api, qs } from './api'
import type { Auditoria, EloCadeia, EntidadeAuditavel, Verificacao } from '../types'

export const auditoriaService = {
  executar: () => api.post<Auditoria>('/auditoria/hash'),
  historico: (limite = 50) => api.get<Auditoria[]>(`/auditoria/hash${qs({ limite })}`),
  cadeia: (limite = 100) => api.get<EloCadeia[]>(`/auditoria/cadeia${qs({ limite })}`),
  verificar: (entidade: EntidadeAuditavel, id: number) => api.get<Verificacao>(`/auditoria/verificar/${entidade}/${id}`),
}
