export type Unidade = 'creditos' | 'toneladas'

export function AlternarUnidade({ valor, onTrocar }: { valor: Unidade; onTrocar: (u: Unidade) => void }) {
  const opcoes: { id: Unidade; rotulo: string }[] = [{ id: 'creditos', rotulo: 'Créditos' }, { id: 'toneladas', rotulo: 'tCO₂e' }]
  return (
    <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-xs" role="group" aria-label="Unidade do gráfico">
      {opcoes.map((o) => (
        <button key={o.id} type="button" onClick={() => onTrocar(o.id)} aria-pressed={valor === o.id}
          className={`rounded-md px-2.5 py-1 font-medium transition ${valor === o.id ? 'bg-white text-brand-700 shadow-sm' : 'text-slate-500 hover:text-slate-700'}`}>
          {o.rotulo}
        </button>
      ))}
    </div>
  )
}
