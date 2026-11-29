import type { ReactNode } from 'react'

export function Tabela({ colunas, children }: { colunas: ReactNode[]; children: ReactNode }) {
  return (
    <div className="-mx-5 overflow-x-auto">
      <table className="min-w-full divide-y divide-slate-100">
        <thead className="bg-slate-50/70">
          <tr>{colunas.map((c, i) => <th key={i} className="th first:pl-5 last:pr-5">{c}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-slate-100">{children}</tbody>
      </table>
    </div>
  )
}
