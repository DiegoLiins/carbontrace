import type { ReactNode } from 'react'
import { Icone, type NomeIcone } from './Icone'

export function Vazio({ children, icone = 'folha', acao }: { children: ReactNode; icone?: NomeIcone; acao?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-3 py-10 text-center">
      <span className="rounded-full bg-slate-100 p-3 text-slate-400"><Icone nome={icone} className="h-6 w-6" /></span>
      <p className="text-sm text-slate-500">{children}</p>
      {acao}
    </div>
  )
}

export function Carregando({ texto = 'Carregando…' }: { texto?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 py-10 text-sm text-slate-500" role="status">
      <span className="h-5 w-5 animate-spin rounded-full border-2 border-brand-200 border-t-brand-600" />
      {texto}
    </div>
  )
}
