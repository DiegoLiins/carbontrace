import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { setUnauthorizedHandler, tokenStore } from '../services/api'
import { authService } from '../services/auth'
import type { Perfil, Usuario } from '../types'
import { AuthContext } from '../hooks/useAuth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [carregando, setCarregando] = useState(true)

  const logout = useCallback(() => {
    tokenStore.clear()
    setUsuario(null)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler(logout)
    if (!tokenStore.get()) {
      setCarregando(false)
      return
    }
    authService
      .usuarioAtual()
      .then(setUsuario)
      .catch(logout)
      .finally(() => setCarregando(false))
  }, [logout])

  const login = useCallback(async (email: string, senha: string) => {
    const r = await authService.login(email, senha)
    tokenStore.set(r.access_token)
    setUsuario(r.usuario)
  }, [])

  const tem = useCallback((...perfis: Perfil[]) => !!usuario && perfis.includes(usuario.perfil), [usuario])

  const valor = useMemo(() => ({ usuario, carregando, login, logout, tem }), [usuario, carregando, login, logout, tem])
  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>
}
