import { createContext, useContext } from 'react'
import type { Perfil, Usuario } from '../types'

export interface AuthCtx {
  usuario: Usuario | null
  carregando: boolean
  login: (email: string, senha: string) => Promise<void>
  entrarAvaliador: (email: string, senha: string) => Promise<void>
  logout: () => Promise<void>
  tem: (...perfis: Perfil[]) => boolean
}

export const AuthContext = createContext<AuthCtx | null>(null)

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth deve ser usado dentro de AuthProvider')
  return ctx
}
