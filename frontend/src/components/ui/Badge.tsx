import type { ReactNode } from 'react'

const VERDE = 'bg-emerald-50 text-emerald-800 ring-emerald-200'
const AMBAR = 'bg-amber-50 text-amber-800 ring-amber-200'
const ROSA = 'bg-rose-50 text-rose-800 ring-rose-200'
const CINZA = 'bg-slate-100 text-slate-600 ring-slate-200'
const AZUL = 'bg-sky-50 text-sky-800 ring-sky-200'

const CORES: Record<string, string> = {
  PENDENTE: AMBAR, PENDENTE_VALIDACAO: AMBAR, EM_ANALISE: AMBAR, AGUARDANDO_CERTIFICACAO: AMBAR, EM_ANDAMENTO: AMBAR, AUDITOR: AMBAR,
  APROVADO: VERDE, VALIDADO: VERDE, APROVADA: VERDE, ATIVO: VERDE, ATIVA: VERDE, INTEGRO: VERDE, CONCLUIDA: VERDE, CONCLUIDO: AZUL, VENDEDOR: VERDE,
  REJEITADO: ROSA, REPROVADO: ROSA, REPROVADA: ROSA, DIVERGENTE: ROSA, SUSPENSO: ROSA, SUSPENSA: ROSA, CANCELADO: ROSA,
  INATIVO: CINZA, INATIVA: CINZA, CANCELADA: CINZA, ENCERRADA: CINZA, APOSENTADO: CINZA,
  VENDIDO: AZUL, COMPRADOR: AZUL, DISPONIVEL: VERDE, RESERVADO: AMBAR,
  ADMINISTRADOR: 'bg-violet-50 text-violet-800 ring-violet-200',
  CERTIFICADORA: 'bg-teal-50 text-teal-800 ring-teal-200',
  FICTICIO: 'bg-amber-100 text-amber-900 ring-amber-300',
}

export function Badge({ valor, children }: { valor: string; children?: ReactNode }) {
  return (
    <span className={`inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${CORES[valor] ?? 'bg-slate-100 text-slate-700 ring-slate-200'}`}>
      {children ?? valor}
    </span>
  )
}
