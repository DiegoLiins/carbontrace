export function Abas<T extends string>({ abas, ativa, onTrocar }: { abas: { id: T; rotulo: string; contador?: number }[]; ativa: T; onTrocar: (id: T) => void }) {
  return (
    <div className="mb-6 flex gap-1 overflow-x-auto rounded-xl border border-slate-200 bg-white p-1 shadow-sm" role="tablist">
      {abas.map((a) => (
        <button key={a.id} type="button" role="tab" aria-selected={a.id === ativa} onClick={() => onTrocar(a.id)}
          className={`flex items-center gap-2 whitespace-nowrap rounded-lg px-4 py-2 text-sm font-medium transition ${a.id === ativa ? 'bg-brand-600 text-white shadow-sm' : 'text-slate-600 hover:bg-slate-100'}`}>
          {a.rotulo}
          {a.contador !== undefined && <span className={`rounded-full px-2 text-xs ${a.id === ativa ? 'bg-white/20' : 'bg-slate-100 text-slate-600'}`}>{a.contador}</span>}
        </button>
      ))}
    </div>
  )
}
