import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { ApiError, setUnauthorizedHandler, tokenStore } from '../services/api'
import { authService } from '../services'
import type { Perfil, Usuario } from '../types'
import { AuthContext } from '../hooks/useAuth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [usuario, setUsuario] = useState<Usuario | null>(null)
  const [carregando, setCarregando] = useState(true)

  const encerrarLocal = useCallback(() => {
    tokenStore.clear()
    setUsuario(null)
  }, [])

  const logout = useCallback(async () => {
    try {
      if (tokenStore.get()) await authService.logout()
    } catch (e) {
      // 401: o servidor já não aceita o token. Outras falhas: a revogação não foi registrada.
      if (!(e instanceof ApiError && e.status === 401)) {
        window.alert(
          'Não foi possível encerrar a sessão no servidor. Ela foi encerrada neste navegador, ' +
            'mas sessões em outros aparelhos continuam válidas até expirar. Entre e saia novamente para revogá-las.',
        )
      }
    } finally {
      encerrarLocal()
    }
  }, [encerrarLocal])

  useEffect(() => {
    setUnauthorizedHandler(encerrarLocal)
    if (!tokenStore.get()) {
      setCarregando(false)
      return
    }
    authService
      .usuarioAtual()
      .then(setUsuario)
      .catch(encerrarLocal)
      .finally(() => setCarregando(false))
  }, [encerrarLocal])

  const login = useCallback(async (email: string, senha: string) => {
    const r = await authService.login(email, senha)
    tokenStore.set(r.access_token)
    setUsuario(r.usuario)
  }, [])

  const entrarAvaliador = useCallback(async (loginAvaliador: string, senha: string) => {
    const r = await authService.entrarAvaliador(loginAvaliador, senha)
    tokenStore.set(r.access_token)
    setUsuario(r.usuario)
  }, [])

  const tem = useCallback((...perfis: Perfil[]) => !!usuario && perfis.includes(usuario.perfil), [usuario])

  const valor = useMemo(() => ({ usuario, carregando, login, entrarAvaliador, logout, tem }), [usuario, carregando, login, entrarAvaliador, logout, tem])
  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>
}
