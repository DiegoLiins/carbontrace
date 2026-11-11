import type { ButtonHTMLAttributes, ReactNode } from 'react'

export function Card({ title, actions, children, className = '' }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-xl border border-slate-200 bg-white shadow-sm ${className}`}>
      {(title || actions) && (
        <header className="flex items-center justify-between gap-3 border-b border-slate-100 px-5 py-3">
          <h2 className="text-sm font-semibold text-slate-700">{title}</h2>
          <div className="flex items-center gap-2">{actions}</div>
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  )
}

type Variante = 'primary' | 'secondary' | 'danger' | 'ghost'
const VARIANTES: Record<Variante, string> = {
  primary: 'bg-brand-600 text-white hover:bg-brand-700 disabled:bg-brand-300',
  secondary: 'border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:text-slate-400',
  danger: 'bg-rose-600 text-white hover:bg-rose-700 disabled:bg-rose-300',
  ghost: 'text-brand-700 hover:bg-brand-50',
}

export function Button({ variant = 'primary', className = '', ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variante }) {
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition disabled:cursor-not-allowed ${VARIANTES[variant]} ${className}`}
      {...props}
    />
  )
}

const CORES: Record<string, string> = {
  PENDENTE: 'bg-amber-100 text-amber-800',
  VALIDADO: 'bg-emerald-100 text-emerald-800',
  APROVADO: 'bg-emerald-100 text-emerald-800',
  ATIVO: 'bg-emerald-100 text-emerald-800',
  INTEGRO: 'bg-emerald-100 text-emerald-800',
  REJEITADO: 'bg-rose-100 text-rose-800',
  DIVERGENTE: 'bg-rose-100 text-rose-800',
  INATIVO: 'bg-slate-200 text-slate-600',
  VENDIDO: 'bg-sky-100 text-sky-800',
  ADMIN: 'bg-violet-100 text-violet-800',
  VENDEDOR: 'bg-emerald-100 text-emerald-800',
  COMPRADOR: 'bg-sky-100 text-sky-800',
  AUDITOR: 'bg-amber-100 text-amber-800',
}

export function Badge({ valor, children }: { valor: string; children?: ReactNode }) {
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${CORES[valor] ?? 'bg-slate-100 text-slate-700'}`}>
      {children ?? valor}
    </span>
  )
}

export function Alert({ tipo = 'erro', children }: { tipo?: 'erro' | 'sucesso' | 'info'; children: ReactNode }) {
  const cls = {
    erro: 'border-rose-200 bg-rose-50 text-rose-800',
    sucesso: 'border-emerald-200 bg-emerald-50 text-emerald-800',
    info: 'border-sky-200 bg-sky-50 text-sky-800',
  }[tipo]
  return <div role="alert" className={`rounded-lg border px-4 py-3 text-sm ${cls}`}>{children}</div>
}

export function Stat({ label, valor, detalhe, icone }: { label: string; valor: ReactNode; detalhe?: ReactNode; icone?: ReactNode }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p>
        {icone && <span className="text-lg">{icone}</span>}
      </div>
      <p className="mt-2 text-2xl font-bold text-slate-800">{valor}</p>
      {detalhe && <p className="mt-1 text-xs text-slate-500">{detalhe}</p>}
    </div>
  )
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="label">{label}</span>
      {children}
    </label>
  )
}

export function Vazio({ children }: { children: ReactNode }) {
  return <p className="py-8 text-center text-sm text-slate-400">{children}</p>
}

export function Modal({ titulo, aberto, onFechar, children }: { titulo: string; aberto: boolean; onFechar: () => void; children: ReactNode }) {
  if (!aberto) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4" onClick={onFechar}>
      <div className="w-full max-w-lg rounded-xl bg-white shadow-xl" onClick={(e) => e.stopPropagation()} role="dialog" aria-label={titulo}>
        <header className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
          <h3 className="font-semibold text-slate-800">{titulo}</h3>
          <button onClick={onFechar} className="text-slate-400 hover:text-slate-600" aria-label="Fechar">✕</button>
        </header>
        <div className="p-5">{children}</div>
      </div>
    </div>
  )
}

export function PageHeader({ titulo, subtitulo, acoes }: { titulo: string; subtitulo?: string; acoes?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-bold text-slate-800">{titulo}</h1>
        {subtitulo && <p className="mt-1 text-sm text-slate-500">{subtitulo}</p>}
      </div>
      <div className="flex gap-2">{acoes}</div>
    </div>
  )
}
