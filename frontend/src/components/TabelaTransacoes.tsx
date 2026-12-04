import type { ReactNode } from 'react'
import { StatusBadge, Tabela } from './ui'
import type { Transacao } from '../types'
import { dataHora, moeda, status, toneladas } from '../utils/format'

export function TabelaTransacoes({ itens, acoes }: { itens: Transacao[]; acoes?: (t: Transacao) => ReactNode }) {
  return (
    <>
    <ul className="-mx-5 divide-y divide-slate-100 sm:hidden">
      {itens.map((t) => (
        <li key={t.id_transacao} className="space-y-2 px-5 py-4">
          <div className="flex items-center justify-between gap-2">
            <span className="font-mono text-xs text-slate-500">#{t.id_transacao} · {status(t.tipo)}</span>
            <StatusBadge valor={t.status} />
          </div>
          <p className="text-sm text-slate-800">{t.empresa_origem.razao_social} → {t.empresa_destino.razao_social}</p>
          <p className="text-sm font-semibold text-slate-900">
            {toneladas(t.quantidade_total)}{t.valor_total ? ` · ${moeda(t.valor_total)}` : ''}
          </p>
          <p className="text-xs text-slate-500">
            {dataHora(t.data_transacao)}
            {t.auditorias[0] && ` · ${status(t.auditorias[0].resultado)} por ${t.auditorias[0].auditor.nome}`}
          </p>
          {t.auditorias[0]?.parecer && <p className="text-xs italic text-slate-500">“{t.auditorias[0].parecer}”</p>}
          {acoes && <div className="pt-1">{acoes(t)}</div>}
        </li>
      ))}
    </ul>
    <div className="hidden sm:block">
    <Tabela colunas={['#', 'Tipo', 'Origem → destino', 'Quantidade', 'Valor', 'Data', 'Status', '']}>
      {itens.map((t) => (
        <tr key={t.id_transacao}>
          <td className="td pl-5 font-mono text-xs">#{t.id_transacao}</td>
          <td className="td">{status(t.tipo)}</td>
          <td className="td text-sm">{t.empresa_origem.razao_social} → {t.empresa_destino.razao_social}</td>
          <td className="td">{toneladas(t.quantidade_total)}</td>
          <td className="td">{t.valor_total ? moeda(t.valor_total) : '—'}</td>
          <td className="td text-xs">{dataHora(t.data_transacao)}</td>
          <td className="td">
            <StatusBadge valor={t.status} />
            {t.auditorias[0] && <p className="mt-1 text-xs text-slate-500" title={t.auditorias[0].parecer ?? ''}>{status(t.auditorias[0].resultado)} por {t.auditorias[0].auditor.nome}</p>}
          </td>
          <td className="td pr-5">{acoes?.(t)}</td>
        </tr>
      ))}
    </Tabela>
    </div>
    </>
  )
}
