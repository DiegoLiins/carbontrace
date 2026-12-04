import { useEffect, useRef } from 'react'

/** Executa `acao` a cada `ms` milissegundos enquanto a aba estiver visível; `null` desliga. */
export function useIntervalo(acao: () => void, ms: number | null) {
  const ref = useRef(acao)
  useEffect(() => {
    ref.current = acao
  })
  useEffect(() => {
    if (ms === null) return
    const id = window.setInterval(() => {
      if (document.visibilityState === 'visible') ref.current()
    }, ms)
    return () => window.clearInterval(id)
  }, [ms])
}
