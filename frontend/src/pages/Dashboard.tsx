import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Alert, Badge, Card, PageHeader, Stat, Vazio } from '../components/ui'
import { dataHora, moeda, numero, STATUS_CREDITO, TIPOS, toneladas } from '../lib/format'
import type { Dashboard as D, StatusCredito } from '../lib/types'
import { useApi } from '../lib/useApi'

const CORES_STATUS: Record<StatusCredito, string> = { PENDENTE: '#f59e0b', VALIDADO: '#10b981', REJEITADO: '#f43f5e', VENDIDO: '#0ea5e9' }
const CORES = ['#059669', '#0ea5e9', '#f59e0b', '#8b5cf6', '#f43f5e', '#14b8a6', '#64748b']

export default function Dashboard() {
  const { dados: d, erro } = useApi<D>('/dashboard')
  if (erro) return <Alert>{erro}</Alert>
  if (!d) return <Vazio>Carregando…</Vazio>

  const status = (Object.keys(d.creditos_por_status) as StatusCredito[]).map((s) => ({
    nome: STATUS_CREDITO[s], valor: d.creditos_por_status[s], cor: CORES_STATUS[s],
  }))
  const tipos = d.toneladas_por_tipo.map((t) => ({ nome: TIPOS[t.tipo], toneladas: t.toneladas }))

  return (
    <>
      <PageHeader titulo="Dashboard" subtitulo="Visão consolidada do mercado de créditos de carbono" />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="CO₂ evitado (validado)" valor={toneladas(d.toneladas_validadas)} detalhe={`${toneladas(d.toneladas_pendentes)} aguardando validação`} icone="🌍" />
        <Stat label="CO₂ comercializado" valor={toneladas(d.toneladas_vendidas)} detalhe={`${d.total_transacoes} transações`} icone="🔁" />
        <Stat label="Volume financeiro" valor={moeda(d.volume_financeiro)} icone="💰" />
        <Stat label="Projetos" valor={d.total_projetos} detalhe={`${d.projetos_ativos} ativos · ${d.total_creditos} créditos`} icone="🌱" />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card title="Transações por mês" className="lg:col-span-2">
          {d.transacoes_por_mes.length === 0 ? <Vazio>Nenhuma transação registrada.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={d.transacoes_por_mes}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="mes" fontSize={12} />
                <YAxis yAxisId="t" fontSize={12} />
                <YAxis yAxisId="v" orientation="right" fontSize={12} />
                <Tooltip formatter={(v: number, n: string) => (n === 'Valor (R$)' ? moeda(v) : numero(v))} />
                <Legend />
                <Line yAxisId="t" type="monotone" dataKey="toneladas" name="Toneladas" stroke="#059669" strokeWidth={2} />
                <Line yAxisId="v" type="monotone" dataKey="valor" name="Valor (R$)" stroke="#0ea5e9" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </Card>
        <Card title="Créditos por status">
          {d.total_creditos === 0 ? <Vazio>Nenhum crédito gerado.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={status.filter((s) => s.valor > 0)} dataKey="valor" nameKey="nome" innerRadius={55} outerRadius={90} paddingAngle={2}>
                  {status.filter((s) => s.valor > 0).map((s) => <Cell key={s.nome} fill={s.cor} />)}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card title="CO₂ evitado por tipo de projeto" className="lg:col-span-2">
          {tipos.length === 0 ? <Vazio>Sem créditos validados.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={tipos}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="nome" fontSize={11} />
                <YAxis fontSize={12} />
                <Tooltip formatter={(v: number) => toneladas(v)} />
                <Bar dataKey="toneladas" name="tCO₂e">
                  {tipos.map((_, i) => <Cell key={i} fill={CORES[i % CORES.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
        <Card title="Integridade (última auditoria)">
          {d.ultima_auditoria ? (
            <div className="space-y-2 text-sm">
              <Badge valor={d.ultima_auditoria.integro ? 'INTEGRO' : 'DIVERGENTE'}>
                {d.ultima_auditoria.integro ? 'Íntegro' : 'Divergências encontradas'}
              </Badge>
              <p className="text-slate-600">{d.ultima_auditoria.registros_integros}/{d.ultima_auditoria.total_registros} registros íntegros</p>
              <p className="text-xs text-slate-400">{dataHora(d.ultima_auditoria.criado_em)} · {d.ultima_auditoria.executor.nome}</p>
            </div>
          ) : <Vazio>Nenhuma auditoria executada.</Vazio>}
        </Card>
      </div>

      <Card title="Últimas transações" className="mt-6">
        {d.ultimas_transacoes.length === 0 ? <Vazio>Nenhuma transação.</Vazio> : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-100">
              <thead><tr><th className="th">Data</th><th className="th">Crédito</th><th className="th">Vendedor</th><th className="th">Comprador</th><th className="th">Toneladas</th><th className="th">Valor</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {d.ultimas_transacoes.map((t) => (
                  <tr key={t.id}>
                    <td className="td">{dataHora(t.criado_em)}</td>
                    <td className="td font-mono text-xs">{t.credito.codigo_serial}</td>
                    <td className="td">{t.vendedor.nome}</td>
                    <td className="td">{t.comprador.nome}</td>
                    <td className="td">{toneladas(t.toneladas_co2)}</td>
                    <td className="td font-semibold">{moeda(t.valor_total)}</td>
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
