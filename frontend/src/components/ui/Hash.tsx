import { useState } from 'react'
import { hashCurto } from '../../utils/format'
import { Icone } from './Icone'

/** Exibe um HASH SHA-256 abreviado, com o valor completo no título e botão de copiar. */
export function Hash({ valor, completo = false }: { valor: string; completo?: boolean }) {
  const [copiado, setCopiado] = useState(false)
  async function copiar() {
    await navigator.clipboard?.writeText(valor)
    setCopiado(true)
    setTimeout(() => setCopiado(false), 1500)
  }
  return (
    <span className="inline-flex max-w-full items-center gap-1.5 rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-700" title={valor}>
      <span className={completo ? 'break-all' : 'truncate'}>{completo ? valor : hashCurto(valor)}</span>
      <button type="button" onClick={copiar} className="shrink-0 text-slate-400 hover:text-brand-700" aria-label="Copiar HASH">
        <Icone nome={copiado ? 'check' : 'copiar'} className="h-3.5 w-3.5" />
      </button>
    </span>
  )
}
