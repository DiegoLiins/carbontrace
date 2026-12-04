import { useCallback, useEffect, useRef, useState } from 'react'

/**
 * Carrega dados de um serviço. `chave` identifica a consulta (mude-a para recarregar com novos filtros);
 * use `null` para não carregar.
 */
export function useApi<T>(chave: string | null, carregar: () => Promise<T>) {
  const [dados, setDados] = useState<T | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(chave !== null)
  const carregarRef = useRef(carregar)

  useEffect(() => {
    carregarRef.current = carregar
  })

  const recarregar = useCallback(async () => {
    if (chave === null) return
    setCarregando(true)
    setErro(null)
    try {
      setDados(await carregarRef.current())
    } catch (e) {
      setErro((e as Error).message)
    } finally {
      setCarregando(false)
    }
  }, [chave])

  /** Recarrega em segundo plano, sem mostrar o carregamento (atualização ao vivo). */
  const atualizar = useCallback(async () => {
    if (chave === null) return
    try {
      setDados(await carregarRef.current())
    } catch {
      /* mantém os dados atuais; a próxima atualização tenta de novo */
    }
  }, [chave])

  useEffect(() => {
    recarregar()
  }, [recarregar])

  return { dados, erro, carregando, recarregar, atualizar }
}
