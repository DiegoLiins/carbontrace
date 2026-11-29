import type { ReactNode } from 'react'
import { StatusBadge, Tabela } from './ui'
import type { Transacao } from '../types'
import { dataHora, moeda, status, toneladas } from '../utils/format'

export function TabelaTransacoes({ itens, acoes }: { itens: Transacao[]; acoes?: (t: Transacao) => ReactNode }) {
  return (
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
  )
}
