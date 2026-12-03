import type { ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import { Carregando } from './components/ui'
import { AuthProvider } from './components/AuthProvider'
import { useAuth } from './hooks/useAuth'
import type { Perfil } from './types'
import Auditoria from './pages/Auditoria'
import Cadastros from './pages/Cadastros'
import Certificacao from './pages/Certificacao'
import Comprar from './pages/Comprar'
import Certificado from './pages/Certificado'
import Comprovante from './pages/Comprovante'
import CreditoDetalhes from './pages/CreditoDetalhes'
import Creditos from './pages/Creditos'
import Dashboard from './pages/Dashboard'
import Empresas from './pages/Empresas'
import Integridade from './pages/Integridade'
import Login from './pages/Login'
import FinalizarCompra from './pages/FinalizarCompra'
import MinhasCompras from './pages/MinhasCompras'
import PainelSimposio from './pages/PainelSimposio'
import ProjetoDetalhes from './pages/ProjetoDetalhes'
import ProjetoFormulario from './pages/ProjetoFormulario'
import Projetos from './pages/Projetos'
import Registro from './pages/Registro'
import Relatorios from './pages/Relatorios'
import Transacoes from './pages/Transacoes'
import Usuarios from './pages/Usuarios'
import Verificar from './pages/Verificar'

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
          <Route path="/verificar/:hash" element={<Verificar />} />
          <Route path="/painel" element={<Protegida perfis={['ADMINISTRADOR', 'AUDITOR']}><PainelSimposio /></Protegida>} />
          <Route element={<Protegida><AppLayout /></Protegida>}>
            <Route index element={<Dashboard />} />
            <Route path="projetos" element={<Projetos />} />
            <Route path="projetos/novo" element={<Protegida perfis={['VENDEDOR']}><ProjetoFormulario /></Protegida>} />
            <Route path="projetos/:id" element={<ProjetoDetalhes />} />
            <Route path="projetos/:id/editar" element={<Protegida perfis={['VENDEDOR']}><ProjetoFormulario /></Protegida>} />
            <Route path="creditos" element={<Creditos />} />
            <Route path="creditos/:id" element={<CreditoDetalhes />} />
            <Route path="mercado" element={<Protegida perfis={['ADMINISTRADOR', 'VENDEDOR', 'COMPRADOR']}><Comprar /></Protegida>} />
            <Route path="comprar" element={<Navigate to="/mercado" replace />} />
            <Route path="comprar/:id" element={<Protegida perfis={['COMPRADOR', 'VENDEDOR']}><FinalizarCompra /></Protegida>} />
            <Route path="minhas-compras" element={<Protegida perfis={['COMPRADOR', 'VENDEDOR']}><MinhasCompras /></Protegida>} />
            <Route path="minhas-compras/:id" element={<Protegida perfis={['COMPRADOR', 'VENDEDOR']}><Comprovante /></Protegida>} />
            <Route path="minhas-compras/:id/certificado" element={<Protegida perfis={['COMPRADOR', 'VENDEDOR']}><Certificado /></Protegida>} />
            <Route path="transacoes" element={<Transacoes />} />
            <Route path="auditoria" element={<Protegida perfis={['ADMINISTRADOR', 'AUDITOR']}><Auditoria /></Protegida>} />
            <Route path="integridade" element={<Protegida perfis={['ADMINISTRADOR', 'AUDITOR']}><Integridade /></Protegida>} />
            <Route path="relatorios" element={<Relatorios />} />
            <Route path="certificacao" element={<Protegida perfis={['CERTIFICADORA']}><Certificacao /></Protegida>} />
            <Route path="empresas" element={<Protegida perfis={['ADMINISTRADOR']}><Empresas /></Protegida>} />
            <Route path="cadastros" element={<Protegida perfis={['ADMINISTRADOR']}><Cadastros /></Protegida>} />
            <Route path="usuarios" element={<Protegida perfis={['ADMINISTRADOR']}><Usuarios /></Protegida>} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
