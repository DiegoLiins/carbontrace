import type { ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import { Vazio } from './components/ui'
import { AuthProvider } from './components/AuthProvider'
import { useAuth } from './hooks/useAuth'
import type { Perfil } from './types'
import Auditoria from './pages/Auditoria'
import Creditos from './pages/Creditos'
import Dashboard from './pages/Dashboard'
import Login from './pages/Login'
import Mercado from './pages/Mercado'
import Projetos from './pages/Projetos'
import Registro from './pages/Registro'
import Relatorios from './pages/Relatorios'
import Transacoes from './pages/Transacoes'
import Usuarios from './pages/Usuarios'

function Protegida({ children, perfis }: { children: ReactNode; perfis?: Perfil[] }) {
  const { usuario, carregando, tem } = useAuth()
  if (carregando) return <Vazio>Carregando…</Vazio>
  if (!usuario) return <Navigate to="/login" replace />
  if (perfis && !tem(...perfis)) return <Navigate to="/" replace />
  return <>{children}</>
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/registrar" element={<Registro />} />
          <Route element={<Protegida><AppLayout /></Protegida>}>
            <Route index element={<Dashboard />} />
            <Route path="projetos" element={<Projetos />} />
            <Route path="creditos" element={<Creditos />} />
            <Route path="mercado" element={<Mercado />} />
            <Route path="transacoes" element={<Transacoes />} />
            <Route path="auditoria" element={<Auditoria />} />
            <Route path="relatorios" element={<Relatorios />} />
            <Route path="usuarios" element={<Protegida perfis={['ADMIN']}><Usuarios /></Protegida>} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
