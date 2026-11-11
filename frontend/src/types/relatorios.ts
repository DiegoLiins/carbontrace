import type { Auditoria } from './auditoria'
import type { StatusCredito } from './creditos'
import type { TipoProjeto } from './projetos'
import type { Transacao } from './transacoes'
import type { Perfil } from './usuarios'

export interface RelatorioCO2 {
  total_toneladas_evitadas: string
  total_toneladas_vendidas: string
  total_creditos_validados: number
  por_projeto: {
    projeto_id: number
    projeto: string
    tipo: TipoProjeto
    creditos: number
    toneladas_validadas: string
    toneladas_vendidas: string
  }[]
  por_ano: { ano: number; toneladas_validadas: string; toneladas_vendidas: string }[]
  por_tipo: Record<TipoProjeto, string>
  gerado_em: string
}

export interface Dashboard {
  total_projetos: number
  projetos_ativos: number
  total_creditos: number
  creditos_por_status: Record<StatusCredito, number>
  toneladas_validadas: string
  toneladas_vendidas: string
  toneladas_pendentes: string
  volume_financeiro: string
  total_transacoes: number
  usuarios_por_perfil: Partial<Record<Perfil, number>>
  transacoes_por_mes: { mes: string; quantidade: number; toneladas: number; valor: number }[]
  toneladas_por_tipo: { tipo: TipoProjeto; toneladas: number }[]
  ultimas_transacoes: Transacao[]
  ultima_auditoria: Auditoria | null
}
