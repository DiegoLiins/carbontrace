import type { ReactNode } from 'react'
import { Icone } from './Icone'

const ESTILOS = {
  erro: { cls: 'border-rose-200 bg-rose-50 text-rose-800', icone: 'alerta' as const },
  sucesso: { cls: 'border-emerald-200 bg-emerald-50 text-emerald-800', icone: 'check' as const },
  info: { cls: 'border-sky-200 bg-sky-50 text-sky-800', icone: 'info' as const },
  aviso: { cls: 'border-amber-200 bg-amber-50 text-amber-900', icone: 'alerta' as const },
}

export function Alert({ tipo = 'erro', children }: { tipo?: keyof typeof ESTILOS; children: ReactNode }) {
  const e = ESTILOS[tipo]
  return (
    <div role={tipo === 'erro' ? 'alert' : 'status'} className={`flex gap-3 rounded-xl border px-4 py-3 text-sm ${e.cls}`}>
      <Icone nome={e.icone} className="mt-0.5 h-4 w-4 shrink-0" />
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  )
}
