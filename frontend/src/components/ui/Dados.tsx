import type { ReactNode } from 'react'

/** Lista de pares rótulo/valor para telas de detalhe. */
export function Dados({ itens, colunas = 2 }: { itens: { rotulo: string; valor: ReactNode }[]; colunas?: 2 | 3 | 4 }) {
  const grade = { 2: 'sm:grid-cols-2', 3: 'sm:grid-cols-3', 4: 'sm:grid-cols-2 lg:grid-cols-4' }[colunas]
  return (
    <dl className={`grid gap-4 ${grade}`}>
      {itens.map((i) => (
        <div key={i.rotulo} className="min-w-0">
          <dt className="label">{i.rotulo}</dt>
          <dd className="text-sm text-slate-800">{i.valor}</dd>
        </div>
      ))}
    </dl>
  )
}
