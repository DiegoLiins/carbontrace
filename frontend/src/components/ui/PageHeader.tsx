import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Icone } from './Icone'

export function PageHeader({ titulo, subtitulo, acoes, voltar, etiqueta }: { titulo: ReactNode; subtitulo?: ReactNode; acoes?: ReactNode; voltar?: { to: string; label: string }; etiqueta?: ReactNode }) {
  return (
    <div className="mb-6">
      {voltar && (
        <Link to={voltar.to} className="mb-3 inline-flex items-center gap-1 text-sm font-medium text-slate-500 hover:text-brand-700">
          <Icone nome="voltar" className="h-4 w-4" /> {voltar.label}
        </Link>
      )}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">{titulo}</h1>
            {etiqueta}
          </div>
          {subtitulo && <p className="mt-1 max-w-3xl text-sm text-slate-500">{subtitulo}</p>}
        </div>
        {acoes && <div className="flex flex-wrap gap-2">{acoes}</div>}
      </div>
    </div>
  )
}
