import type { ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import { Carregando } from './components/ui'
import { AuthProvider } from './components/AuthProvider'
import { useAuth } from './hooks/useAuth'
import type { Perfil } from './types'
import Auditoria from './pages/Auditoria'
import CreditoDetalhes from './pages/CreditoDetalhes'
import Creditos from './pages/Creditos'
import Dashboard from './pages/Dashboard'
import Integridade from './pages/Integridade'
import Login from './pages/Login'
import Mercado from './pages/Mercado'
import ProjetoDetalhes from './pages/ProjetoDetalhes'
import ProjetoFormulario from './pages/ProjetoFormulario'
import Projetos from './pages/Projetos'
import Registro from './pages/Registro'
import Relatorios from './pages/Relatorios'
import Transacoes from './pages/Transacoes'
import Usuarios from './pages/Usuarios'

/** Controle de navegação por perfil (experiência do usuário). A autorização real é feita no backend. */
function Protegida({ children, perfis }: { children: ReactNode; perfis?: Perfil[] }) {
  const { usuario, carregando, tem } = useAuth()
  if (carregando) return <Carregando />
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
            <Route path="projetos/novo" element={<Protegida perfis={['VENDEDOR', 'ADMIN']}><ProjetoFormulario /></Protegida>} />
            <Route path="projetos/:id" element={<ProjetoDetalhes />} />
            <Route path="projetos/:id/editar" element={<Protegida perfis={['VENDEDOR', 'ADMIN']}><ProjetoFormulario /></Protegida>} />
            <Route path="creditos" element={<Creditos />} />
            <Route path="creditos/:id" element={<CreditoDetalhes />} />
            <Route path="mercado" element={<Protegida perfis={['ADMIN', 'VENDEDOR', 'COMPRADOR']}><Mercado /></Protegida>} />
            <Route path="transacoes" element={<Transacoes />} />
            <Route path="auditoria" element={<Protegida perfis={['ADMIN', 'AUDITOR']}><Auditoria /></Protegida>} />
            <Route path="integridade" element={<Protegida perfis={['ADMIN', 'AUDITOR']}><Integridade /></Protegida>} />
            <Route path="relatorios" element={<Relatorios />} />
            <Route path="usuarios" element={<Protegida perfis={['ADMIN']}><Usuarios /></Protegida>} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
