import type { Auditoria } from './auditoria'
import type { StatusCredito } from './creditos'
import type { TipoProjeto } from './projetos'
import type { Transacao } from './transacoes'

/** Quantidade de créditos (lotes) e soma das toneladas de CO₂e desses créditos. Não são intercambiáveis. */
export interface CreditosETon {
  creditos: number
  toneladas: number
}

/** Modelo de exibição do dashboard. A tela depende só deste tipo; a origem dos dados fica em `services/dashboard.ts`. */
export interface IndicadoresDashboard {
  projetos: { total: number; ativos: number; comCreditosPendentes: number; comCreditosAprovados: number }
  creditos: { gerados: CreditosETon; pendentes: CreditosETon; aprovados: CreditosETon; disponiveis: CreditosETon; comercializados: CreditosETon; rejeitados: CreditosETon }
  transacoes: { quantidade: number; volumeFinanceiro: number }
  toneladasEvitadas: number
  evolucaoMensal: { mes: string; creditosGerados: number; toneladasGeradas: number; transacoes: number; toneladasComercializadas: number }[]
  porStatus: { status: StatusCredito; creditos: number; toneladas: number }[]
  porTipo: { tipo: TipoProjeto; creditosAprovados: number; toneladasEvitadas: number }[]
  porProjeto: { projetoId: number; projeto: string; toneladasEvitadas: number; toneladasComercializadas: number }[]
  ultimaAuditoria: Auditoria | null
  ultimasTransacoes: Transacao[]
  geradoEm: string
}
