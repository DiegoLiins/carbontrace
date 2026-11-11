import { useCallback, useEffect, useState } from 'react'
import { api } from '../services/api'

export function useApi<T>(path: string | null) {
  const [dados, setDados] = useState<T | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)

  const recarregar = useCallback(async () => {
    if (!path) return
    setCarregando(true)
    setErro(null)
    try {
      setDados(await api.get<T>(path))
    } catch (e) {
      setErro((e as Error).message)
    } finally {
      setCarregando(false)
    }
  }, [path])

  useEffect(() => {
    recarregar()
  }, [recarregar])

  return { dados, erro, carregando, recarregar }
}
