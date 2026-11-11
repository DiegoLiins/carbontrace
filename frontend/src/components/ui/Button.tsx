import type { ButtonHTMLAttributes } from 'react'
import { Link } from 'react-router-dom'

type Variante = 'primary' | 'secondary' | 'danger' | 'ghost'

const VARIANTES: Record<Variante, string> = {
  primary: 'bg-brand-600 text-white shadow-sm hover:bg-brand-700 disabled:bg-brand-300',
  secondary: 'border border-slate-300 bg-white text-slate-700 hover:bg-slate-50 disabled:text-slate-400',
  danger: 'bg-rose-600 text-white shadow-sm hover:bg-rose-700 disabled:bg-rose-300',
  ghost: 'text-brand-700 hover:bg-brand-50 disabled:text-slate-400',
}

const BASE = 'inline-flex items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-400 disabled:cursor-not-allowed'

export function Button({ variant = 'primary', className = '', type = 'button', ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variante }) {
  return <button type={type} className={`${BASE} ${VARIANTES[variant]} ${className}`} {...props} />
}

export function ButtonLink({ to, variant = 'primary', className = '', children }: { to: string; variant?: Variante; className?: string; children: React.ReactNode }) {
  return <Link to={to} className={`${BASE} ${VARIANTES[variant]} ${className}`}>{children}</Link>
}
