import type { Transacao } from '../../types'
import { Icone } from '../ui'

type Estado = 'feito' | 'atual' | 'futuro' | 'erro'

function etapas(t: Transacao): { rotulo: string; detalhe?: string; estado: Estado }[] {
  const auditoria = t.auditorias[0]
  const enviado = { rotulo: 'Pedido enviado', estado: 'feito' as Estado }
  if (t.status === 'CANCELADA') {
    const reprovada = auditoria?.resultado === 'REPROVADA'
    return [enviado, { rotulo: reprovada ? 'Reprovada pelo Auditor' : 'Cancelada', detalhe: reprovada ? auditoria.parecer ?? undefined : 'Pedido cancelado antes da auditoria', estado: 'erro' }]
  }
  return [
    enviado,
    { rotulo: 'Em auditoria', detalhe: t.status === 'PENDENTE' ? 'Aguardando o Auditor' : `Aprovada por ${auditoria?.auditor.nome ?? 'Auditor'}`, estado: t.status === 'PENDENTE' ? 'atual' : 'feito' },
    { rotulo: 'Concluída', detalhe: t.status === 'CONCLUIDA' ? 'Créditos na carteira e HASH gravado' : undefined, estado: t.status === 'CONCLUIDA' ? 'feito' : 'futuro' },
  ]
}

const CORES: Record<Estado, string> = {
  feito: 'bg-brand-600 text-white',
  atual: 'bg-amber-400 text-white ring-4 ring-amber-100',
  futuro: 'bg-slate-200 text-slate-500',
  erro: 'bg-rose-600 text-white',
}

/** Andamento da compra: Pedido enviado → Em auditoria → Concluída (ou Cancelada/Reprovada). */
export function EtapasCompra({ transacao, compacto = false }: { transacao: Transacao; compacto?: boolean }) {
  const lista = etapas(transacao)
  return (
    <ol className="flex flex-wrap items-start gap-x-2 gap-y-3">
      {lista.map((e, i) => (
        <li key={e.rotulo} className="flex items-start gap-2">
          <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold ${CORES[e.estado]}`}>
            {e.estado === 'feito' ? <Icone nome="check" className="h-3.5 w-3.5" /> : e.estado === 'erro' ? <Icone nome="fechar" className="h-3.5 w-3.5" /> : i + 1}
          </span>
          <span className="min-w-0">
            <span className={`block text-sm font-medium ${e.estado === 'futuro' ? 'text-slate-400' : 'text-slate-800'}`}>{e.rotulo}</span>
            {!compacto && e.detalhe && <span className="block max-w-[14rem] text-xs text-slate-500">{e.detalhe}</span>}
          </span>
          {i < lista.length - 1 && <span className="mx-1 mt-3 hidden h-px w-8 bg-slate-300 sm:block" aria-hidden />}
        </li>
      ))}
    </ol>
  )
}
