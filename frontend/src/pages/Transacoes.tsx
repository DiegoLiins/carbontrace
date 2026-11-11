import { Alert, Card, PageHeader, Vazio } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import { dataHora, hashCurto, moeda, toneladas } from '../utils/format'
import type { Transacao } from '../types'
import { useApi } from '../hooks/useApi'

export default function Transacoes() {
  const { tem } = useAuth()
  const { dados, erro } = useApi<Transacao[]>('/transacoes')
  return (
    <>
      <PageHeader titulo="Transações" subtitulo={tem('ADMIN', 'AUDITOR') ? 'Todas as transações da plataforma' : 'Suas compras e vendas'} />
      <Card>
        {erro && <Alert>{erro}</Alert>}
        {dados?.length === 0 ? <Vazio>Nenhuma transação.</Vazio> : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-100">
              <thead><tr><th className="th">Código</th><th className="th">Data</th><th className="th">Crédito / Projeto</th><th className="th">Vendedor</th><th className="th">Comprador</th><th className="th">Toneladas</th><th className="th">Preço/t</th><th className="th">Total</th><th className="th">HASH</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {dados?.map((t) => (
                  <tr key={t.id}>
                    <td className="td font-mono text-xs">{t.codigo.slice(0, 15)}…</td>
                    <td className="td whitespace-nowrap">{dataHora(t.criado_em)}</td>
                    <td className="td"><span className="font-mono text-xs">{t.credito.codigo_serial}</span><br /><span className="text-xs text-slate-500">{t.credito.projeto.nome}</span></td>
                    <td className="td">{t.vendedor.nome}</td>
                    <td className="td">{t.comprador.nome}</td>
                    <td className="td">{toneladas(t.toneladas_co2)}</td>
                    <td className="td">{moeda(t.preco_tonelada)}</td>
                    <td className="td font-semibold">{moeda(t.valor_total)}</td>
                    <td className="td font-mono text-xs text-slate-500" title={t.hash_registro}>{hashCurto(t.hash_registro)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  )
}
