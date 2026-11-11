import type { ReactNode } from 'react'

const CORES: Record<string, string> = {
  PENDENTE: 'bg-amber-50 text-amber-800 ring-amber-200',
  VALIDADO: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  APROVADO: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  ATIVO: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  INTEGRO: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  A_VENDA: 'bg-teal-50 text-teal-800 ring-teal-200',
  REJEITADO: 'bg-rose-50 text-rose-800 ring-rose-200',
  DIVERGENTE: 'bg-rose-50 text-rose-800 ring-rose-200',
  INATIVO: 'bg-slate-100 text-slate-600 ring-slate-200',
  VENDIDO: 'bg-sky-50 text-sky-800 ring-sky-200',
  ADMIN: 'bg-violet-50 text-violet-800 ring-violet-200',
  VENDEDOR: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  COMPRADOR: 'bg-sky-50 text-sky-800 ring-sky-200',
  AUDITOR: 'bg-amber-50 text-amber-800 ring-amber-200',
  FICTICIO: 'bg-amber-100 text-amber-900 ring-amber-300',
}

export function Badge({ valor, children }: { valor: string; children?: ReactNode }) {
  return (
    <span className={`inline-flex items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${CORES[valor] ?? 'bg-slate-100 text-slate-700 ring-slate-200'}`}>
      {children ?? valor}
    </span>
  )
}
