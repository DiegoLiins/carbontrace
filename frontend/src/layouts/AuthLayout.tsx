import type { ReactNode } from 'react'
import { Icone, type NomeIcone } from '../components/ui'
import { MODO_DEMONSTRACAO } from '../utils/ambiente'

const DESTAQUES: { icone: NomeIcone; titulo: string; texto: string }[] = [
  { icone: 'folha', titulo: 'Origem rastreável', texto: 'Cada crédito nasce de um projeto ambiental cadastrado.' },
  { icone: 'escudo', titulo: 'Validação independente', texto: 'Somente créditos aprovados por auditores são comercializados.' },
  { icone: 'cadeia', titulo: 'Integridade por HASH', texto: 'Registros encadeados e verificáveis contra adulteração.' },
]

export default function AuthLayout({ titulo, subtitulo, children }: { titulo: string; subtitulo?: string; children: ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <section className="relative hidden overflow-hidden bg-gradient-to-br from-brand-900 via-brand-800 to-emerald-600 p-12 text-white lg:flex lg:flex-col lg:justify-between">
        <div className="pointer-events-none absolute -right-24 -top-24 h-96 w-96 rounded-full bg-emerald-400/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-32 -left-16 h-96 w-96 rounded-full bg-teal-300/10 blur-3xl" />
        <div className="relative flex items-center gap-3">
          <img src="/favicon.svg" alt="" className="h-11 w-11" />
          <span className="text-2xl font-bold tracking-tight">CarbonTrace</span>
        </div>
        <div className="relative max-w-md">
          <h2 className="text-4xl font-bold leading-tight">Créditos de carbono com transparência do projeto à compensação.</h2>
          <ul className="mt-10 space-y-6">
            {DESTAQUES.map((d) => (
              <li key={d.titulo} className="flex gap-4">
                <span className="rounded-xl bg-white/10 p-2.5"><Icone nome={d.icone} className="h-5 w-5" /></span>
                <div>
                  <p className="font-semibold">{d.titulo}</p>
                  <p className="text-sm text-brand-100">{d.texto}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
        <p className="relative text-xs text-brand-200">Plataforma acadêmica{MODO_DEMONSTRACAO && ' · ambiente de demonstração com dados fictícios'}.</p>
      </section>
      <section className="flex items-center justify-center bg-slate-50 p-6 sm:p-10">
        <div className="w-full max-w-md">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <img src="/favicon.svg" alt="" className="h-10 w-10" />
            <span className="text-xl font-bold text-slate-800">CarbonTrace</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">{titulo}</h1>
          {subtitulo && <p className="mt-1 text-sm text-slate-500">{subtitulo}</p>}
          <div className="mt-8">{children}</div>
        </div>
      </section>
    </div>
  )
}
