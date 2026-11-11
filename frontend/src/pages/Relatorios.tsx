import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Alert, Button, Card, PageHeader, Stat, Vazio } from '../components/ui'
import { api, qs } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { dataHora, TIPOS, toneladas } from '../utils/format'
import type { RelatorioCO2, TipoProjeto } from '../types'
import { useApi } from '../hooks/useApi'

export default function Relatorios() {
  const { tem } = useAuth()
  const [f, setF] = useState({ ano_inicio: '', ano_fim: '', tipo: '', meus: false })
  const query = qs({ ano_inicio: f.ano_inicio, ano_fim: f.ano_fim, tipo: f.tipo, meus: f.meus || undefined })
  const { dados: r, erro } = useApi<RelatorioCO2>(`/relatorios/co2${query}`)

  const porAno = r?.por_ano.map((l) => ({ ano: String(l.ano), validadas: Number(l.toneladas_validadas), vendidas: Number(l.toneladas_vendidas) })) ?? []

  return (
    <>
      <PageHeader titulo="Relatório de CO₂ evitado" subtitulo="Toneladas de CO₂ equivalente evitadas por créditos validados (inclui créditos já vendidos)"
        acoes={<Button variant="secondary" onClick={() => api.download(`/relatorios/co2.csv${query}`, 'relatorio-co2.csv')}>Exportar CSV</Button>} />
      <Card className="mb-6">
        <div className="flex flex-wrap items-end gap-3">
          <label><span className="label">Ano inicial</span><input className="input w-32" type="number" min={2000} max={2100} value={f.ano_inicio} onChange={(e) => setF({ ...f, ano_inicio: e.target.value })} /></label>
          <label><span className="label">Ano final</span><input className="input w-32" type="number" min={2000} max={2100} value={f.ano_fim} onChange={(e) => setF({ ...f, ano_fim: e.target.value })} /></label>
          <label><span className="label">Tipo de projeto</span>
            <select className="input w-56" value={f.tipo} onChange={(e) => setF({ ...f, tipo: e.target.value })}>
              <option value="">Todos</option>
              {Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          {tem('VENDEDOR') && (
            <label className="flex items-center gap-2 pb-2 text-sm text-slate-600">
              <input type="checkbox" checked={f.meus} onChange={(e) => setF({ ...f, meus: e.target.checked })} /> Somente meus projetos
            </label>
          )}
        </div>
      </Card>
      {erro && <Alert>{erro}</Alert>}
      {r && (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <Stat label="Total evitado" valor={toneladas(r.total_toneladas_evitadas)} icone="🌍" />
            <Stat label="Total comercializado" valor={toneladas(r.total_toneladas_vendidas)} icone="🔁" />
            <Stat label="Créditos validados" valor={r.total_creditos_validados} detalhe={`Gerado em ${dataHora(r.gerado_em)}`} icone="✅" />
          </div>
          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <Card title="Por ano de referência">
              {porAno.length === 0 ? <Vazio>Sem dados.</Vazio> : (
                <ResponsiveContainer width="100%" height={260}>
                  <BarChart data={porAno}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="ano" fontSize={12} />
                    <YAxis fontSize={12} />
                    <Tooltip formatter={(v: number) => toneladas(v)} />
                    <Legend />
                    <Bar dataKey="validadas" name="Evitadas (validadas)" fill="#059669" />
                    <Bar dataKey="vendidas" name="Vendidas" fill="#0ea5e9" />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </Card>
            <Card title="Por tipo de projeto">
              <ul className="divide-y divide-slate-100 text-sm">
                {(Object.entries(r.por_tipo) as [TipoProjeto, string][]).map(([tipo, t]) => (
                  <li key={tipo} className="flex justify-between py-2"><span>{TIPOS[tipo]}</span><span className="font-semibold">{toneladas(t)}</span></li>
                ))}
              </ul>
            </Card>
          </div>
          <Card title="Por projeto" className="mt-6">
            {r.por_projeto.length === 0 ? <Vazio>Sem dados.</Vazio> : (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-100">
                  <thead><tr><th className="th">Projeto</th><th className="th">Tipo</th><th className="th">Créditos validados</th><th className="th">Evitadas</th><th className="th">Vendidas</th></tr></thead>
                  <tbody className="divide-y divide-slate-100">
                    {r.por_projeto.map((l) => (
                      <tr key={l.projeto_id}>
                        <td className="td font-medium">{l.projeto}</td>
                        <td className="td">{TIPOS[l.tipo]}</td>
                        <td className="td">{l.creditos}</td>
                        <td className="td">{toneladas(l.toneladas_validadas)}</td>
                        <td className="td">{toneladas(l.toneladas_vendidas)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </>
      )}
    </>
  )
}
