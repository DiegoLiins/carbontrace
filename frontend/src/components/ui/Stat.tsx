import type { ReactNode } from 'react'
import { Icone, type NomeIcone } from './Icone'

const TONS = {
  verde: 'bg-emerald-50 text-emerald-700',
  azul: 'bg-sky-50 text-sky-700',
  ambar: 'bg-amber-50 text-amber-700',
  violeta: 'bg-violet-50 text-violet-700',
}

export function Stat({ label, valor, detalhe, icone, tom = 'verde' }: { label: string; valor: ReactNode; detalhe?: ReactNode; icone?: NomeIcone; tom?: keyof typeof TONS }) {
  return (
    <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p>
        {icone && <span className={`rounded-lg p-2 ${TONS[tom]}`}><Icone nome={icone} className="h-5 w-5" /></span>}
      </div>
      <p className="mt-1 text-2xl font-bold tracking-tight text-slate-900">{valor}</p>
      {detalhe && <p className="mt-1 text-xs text-slate-500">{detalhe}</p>}
    </div>
  )
}
