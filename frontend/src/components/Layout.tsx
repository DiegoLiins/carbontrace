import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../lib/useAuth'
import { PERFIS } from '../lib/format'
import type { Perfil } from '../lib/types'

const ITENS: { to: string; label: string; icone: string; perfis?: Perfil[] }[] = [
  { to: '/', label: 'Dashboard', icone: '📊' },
  { to: '/projetos', label: 'Projetos', icone: '🌱' },
  { to: '/creditos', label: 'Créditos', icone: '🪙' },
  { to: '/mercado', label: 'Mercado', icone: '🛒' },
  { to: '/transacoes', label: 'Transações', icone: '🔁' },
  { to: '/auditoria', label: 'Auditoria de HASH', icone: '🛡️' },
  { to: '/relatorios', label: 'Relatórios', icone: '📄' },
  { to: '/usuarios', label: 'Usuários', icone: '👥', perfis: ['ADMIN'] },
]

export default function Layout() {
  const { usuario, logout, tem } = useAuth()
  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-64 shrink-0 flex-col bg-brand-900 text-brand-50 md:flex">
        <div className="flex items-center gap-2 px-6 py-5">
          <img src="/favicon.svg" alt="" className="h-8 w-8" />
          <span className="text-lg font-bold tracking-tight">CarbonTrace</span>
        </div>
        <nav className="flex-1 space-y-1 px-3">
          {ITENS.filter((i) => !i.perfis || tem(...i.perfis)).map((i) => (
            <NavLink
              key={i.to}
              to={i.to}
              end={i.to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
                  isActive ? 'bg-brand-700 text-white' : 'text-brand-100 hover:bg-brand-800'
                }`
              }
            >
              <span aria-hidden>{i.icone}</span>
              {i.label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-brand-800 px-6 py-4 text-sm">
          <p className="font-semibold">{usuario?.nome}</p>
          <p className="text-xs text-brand-200">{usuario && PERFIS[usuario.perfil]}</p>
          <button onClick={logout} className="mt-3 text-xs font-semibold text-brand-200 hover:text-white">
            Sair
          </button>
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 md:hidden">
          <span className="font-bold text-brand-800">CarbonTrace</span>
          <button onClick={logout} className="text-sm text-slate-600">Sair</button>
        </header>
        <nav className="flex gap-1 overflow-x-auto border-b border-slate-200 bg-white px-2 py-2 md:hidden">
          {ITENS.filter((i) => !i.perfis || tem(...i.perfis)).map((i) => (
            <NavLink key={i.to} to={i.to} end={i.to === '/'} className="whitespace-nowrap rounded px-2 py-1 text-xs text-slate-600">
              {i.label}
            </NavLink>
          ))}
        </nav>
        <main className="mx-auto w-full max-w-7xl flex-1 p-4 md:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
