import type { ReactNode } from 'react'
import { Icone, type NomeIcone } from '../ui'

const TONS = {
  verde: 'bg-emerald-50 text-emerald-700',
  azul: 'bg-sky-50 text-sky-700',
  ambar: 'bg-amber-50 text-amber-700',
  violeta: 'bg-violet-50 text-violet-700',
  teal: 'bg-teal-50 text-teal-700',
  slate: 'bg-slate-100 text-slate-700',
}

/** Cartão de indicador. `unidade` deixa explícito se o número é contagem de projetos, de créditos ou tCO₂e. */
export function Indicador({ titulo, valor, unidade, secundario, ajuda, icone, tom = 'verde' }: {
  titulo: string; valor: ReactNode; unidade: string; secundario?: ReactNode; ajuda?: string; icone: NomeIcone; tom?: keyof typeof TONS
}) {
  return (
    <div className="flex flex-col rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm" title={ajuda}>
      <div className="flex items-start justify-between gap-3">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{titulo}</p>
        <span className={`rounded-lg p-2 ${TONS[tom]}`}><Icone nome={icone} className="h-5 w-5" /></span>
      </div>
      <p className="mt-1 flex items-baseline gap-1.5">
        <span className="text-3xl font-bold tracking-tight text-slate-900">{valor}</span>
        <span className="text-sm font-medium text-slate-500">{unidade}</span>
      </p>
      {secundario && <p className="mt-1 text-xs text-slate-500">{secundario}</p>}
      {ajuda && <p className="mt-auto pt-3 text-[11px] leading-snug text-slate-400">{ajuda}</p>}
    </div>
  )
}
