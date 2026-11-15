import { useState } from 'react'

/** Executa uma ação da API guardando o estado de envio e a mensagem de erro. */
export function useAcao() {
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)
  async function executar<T>(fn: () => Promise<T>): Promise<T | undefined> {
    setEnviando(true)
    setErro(null)
    try {
      return await fn()
    } catch (e) {
      setErro((e as Error).message)
      return undefined
    } finally {
      setEnviando(false)
    }
  }
  return { enviando, erro, setErro, executar }
}
