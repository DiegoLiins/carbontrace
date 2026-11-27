import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { AvisoDemonstrativo, Badge, Icone } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { PERFIS } from '../utils/format'
import { MENU } from './navegacao'

function Marca() {
  return (
    <div className="flex items-center gap-2.5">
      <img src="/favicon.svg" alt="" className="h-9 w-9" />
      <div className="leading-tight">
        <p className="text-base font-bold tracking-tight text-white">CarbonTrace</p>
        <p className="text-[11px] text-brand-200">Mercado de carbono rastreável</p>
      </div>
    </div>
  )
}

function Menu({ aoNavegar }: { aoNavegar?: () => void }) {
  const { tem } = useAuth()
  return (
    <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4" aria-label="Menu principal">
      {MENU.map((s) => {
        const itens = s.itens.filter((i) => !i.perfis || tem(...i.perfis))
        if (itens.length === 0) return null
        return (
          <div key={s.secao}>
            <p className="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-brand-300/80">{s.secao}</p>
            <div className="space-y-0.5">
              {itens.map((i) => (
                <NavLink key={i.to} to={i.to} end={i.to === '/'} onClick={aoNavegar}
                  className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-white/10 text-white shadow-inner' : 'text-brand-100/90 hover:bg-white/5 hover:text-white'}`}>
                  <Icone nome={i.icone} className="h-[18px] w-[18px]" />
                  {i.label}
                </NavLink>
              ))}
            </div>
          </div>
        )
      })}
    </nav>
  )
}

function Usuario() {
  const { usuario, logout } = useAuth()
  if (!usuario) return null
  return (
    <div className="border-t border-white/10 p-4">
      <div className="flex items-center gap-3">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-500/30 text-sm font-bold text-white">
          {usuario.nome.replace('[FICTÍCIO] ', '').charAt(0).toUpperCase()}
        </span>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold text-white" title={usuario.nome}>{usuario.nome}</p>
          <p className="text-xs text-brand-200">{PERFIS[usuario.perfil]}</p>
        </div>
        <button onClick={logout} className="rounded-md p-1.5 text-brand-200 hover:bg-white/10 hover:text-white" aria-label="Sair" title="Sair">
          <Icone nome="sair" className="h-5 w-5" />
        </button>
      </div>
    </div>
  )
}

export default function AppLayout() {
  const { usuario } = useAuth()
  const [aberto, setAberto] = useState(false)
  const { pathname } = useLocation()

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])

  const lateral = 'flex flex-col bg-gradient-to-b from-brand-900 via-brand-900 to-emerald-950'

  return (
    <div className="flex min-h-screen bg-slate-50">
      <div className="hidden w-64 shrink-0 bg-emerald-950 lg:block print:!hidden">
        <aside className={`${lateral} sticky top-0 h-screen`}>
          <div className="px-6 py-5"><Marca /></div>
          <Menu />
          <Usuario />
        </aside>
      </div>

      {aberto && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true">
          <div className="absolute inset-0 bg-slate-900/60" onClick={() => setAberto(false)} />
          <aside className={`${lateral} absolute inset-y-0 left-0 w-72 shadow-2xl`}>
            <div className="flex items-center justify-between px-5 py-5">
              <Marca />
              <button onClick={() => setAberto(false)} className="rounded-md p-1 text-brand-100 hover:bg-white/10" aria-label="Fechar menu">
                <Icone nome="fechar" className="h-6 w-6" />
              </button>
            </div>
            <Menu aoNavegar={() => setAberto(false)} />
            <Usuario />
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 print:hidden flex items-center justify-between gap-3 border-b border-slate-200 bg-white/90 px-4 py-3 backdrop-blur lg:hidden">
          <button onClick={() => setAberto(true)} className="rounded-md p-1.5 text-slate-600 hover:bg-slate-100" aria-label="Abrir menu">
            <Icone nome="menu" className="h-6 w-6" />
          </button>
          <span className="font-bold text-brand-800">CarbonTrace</span>
          {usuario ? <Badge valor={usuario.perfil}>{PERFIS[usuario.perfil]}</Badge> : <span />}
        </header>
        <div className="print:hidden"><AvisoDemonstrativo /></div>
        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 md:px-8 md:py-8">
          <Outlet />
        </main>
        <footer className="print:hidden border-t border-slate-200 px-4 py-4 text-center text-xs text-slate-400 md:px-8">
          CarbonTrace · projeto acadêmico · as permissões exibidas na interface são apenas navegação; a autorização é verificada no backend.
        </footer>
      </div>
    </div>
  )
}
