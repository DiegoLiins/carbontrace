import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Alert, Button, Card, Carregando, Field, Icone, PageHeader, Stat, Tabela, Vazio } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { relatoriosService, type FiltrosRelatorio } from '../services/relatorios'
import { dataHora, TIPOS, toneladas } from '../utils/format'
import type { TipoProjeto } from '../types'

const CORES = ['#059669', '#0ea5e9', '#f59e0b', '#8b5cf6', '#f43f5e', '#14b8a6', '#64748b']

export default function Relatorios() {
  const { tem } = useAuth()
  const [f, setF] = useState<FiltrosRelatorio>({ ano_inicio: '', ano_fim: '', tipo: '', meus: false })
  const { dados: r, erro, carregando } = useApi(JSON.stringify(f), () => relatoriosService.co2(f))

  const porAno = r?.por_ano.map((l) => ({ ano: String(l.ano), validadas: Number(l.toneladas_validadas), vendidas: Number(l.toneladas_vendidas) })) ?? []
  const porTipo = r ? (Object.entries(r.por_tipo) as [TipoProjeto, string][]).map(([t, v]) => ({ nome: TIPOS[t], valor: Number(v) })).filter((x) => x.valor > 0) : []

  return (
    <>
      <PageHeader titulo="Relatórios ambientais" subtitulo="Toneladas de CO₂ equivalente evitadas pelos créditos validados (inclui os já vendidos)."
        acoes={<Button variant="secondary" onClick={() => relatoriosService.exportarCsv(f)}><Icone nome="download" className="h-4 w-4" />Exportar CSV</Button>} />
      <Card className="mb-6">
        <div className="flex flex-wrap items-end gap-3">
          <Field label="Ano inicial"><input className="input w-32" type="number" min={2000} max={2100} value={f.ano_inicio} onChange={(e) => setF({ ...f, ano_inicio: e.target.value })} /></Field>
          <Field label="Ano final"><input className="input w-32" type="number" min={2000} max={2100} value={f.ano_fim} onChange={(e) => setF({ ...f, ano_fim: e.target.value })} /></Field>
          <Field label="Tipo de projeto">
            <select className="input w-56" value={f.tipo} onChange={(e) => setF({ ...f, tipo: e.target.value as FiltrosRelatorio['tipo'] })}>
              <option value="">Todos</option>
              {Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </Field>
          {tem('VENDEDOR') && (
            <label className="flex items-center gap-2 pb-2 text-sm text-slate-600">
              <input type="checkbox" checked={!!f.meus} onChange={(e) => setF({ ...f, meus: e.target.checked })} /> Somente meus projetos
            </label>
          )}
        </div>
      </Card>
      {erro && <Alert>{erro}</Alert>}
      {carregando && !r && <Carregando />}
      {r && (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <Stat label="Total evitado" valor={toneladas(r.total_toneladas_evitadas)} icone="globo" />
            <Stat label="Total comercializado" valor={toneladas(r.total_toneladas_vendidas)} icone="setas" tom="azul" />
            <Stat label="Créditos validados" valor={r.total_creditos_validados} detalhe={`Gerado em ${dataHora(r.gerado_em)}`} icone="check" tom="ambar" />
          </div>
          <div className="mt-6 grid gap-6 lg:grid-cols-3">
            <Card title="Por ano de referência" className="lg:col-span-2">
              {porAno.length === 0 ? <Vazio icone="documento">Sem dados para os filtros.</Vazio> : (
                <ResponsiveContainer width="100%" height={280}>
                  <BarChart data={porAno}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="ano" fontSize={12} />
                    <YAxis fontSize={12} />
                    <Tooltip formatter={(v: number) => toneladas(v)} />
                    <Legend />
                    <Bar dataKey="validadas" name="Evitadas (validadas)" fill="#059669" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="vendidas" name="Vendidas" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </Card>
            <Card title="Por tipo de projeto">
              {porTipo.length === 0 ? <Vazio icone="folha">Sem dados.</Vazio> : (
                <ResponsiveContainer width="100%" height={280}>
                  <PieChart>
                    <Pie data={porTipo} dataKey="valor" nameKey="nome" outerRadius={90} innerRadius={50} paddingAngle={2}>
                      {porTipo.map((_, i) => <Cell key={i} fill={CORES[i % CORES.length]} />)}
                    </Pie>
                    <Tooltip formatter={(v: number) => toneladas(v)} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              )}
            </Card>
          </div>
          <Card title="Por projeto" className="mt-6">
            {r.por_projeto.length === 0 ? <Vazio>Sem dados.</Vazio> : (
              <Tabela colunas={['Projeto', 'Tipo', 'Créditos validados', 'Evitadas', 'Vendidas']}>
                {r.por_projeto.map((l) => (
                  <tr key={l.projeto_id}>
                    <td className="td pl-5 font-medium">{l.projeto}</td>
                    <td className="td">{TIPOS[l.tipo]}</td>
                    <td className="td">{l.creditos}</td>
                    <td className="td">{toneladas(l.toneladas_validadas)}</td>
                    <td className="td pr-5">{toneladas(l.toneladas_vendidas)}</td>
                  </tr>
                ))}
              </Tabela>
            )}
          </Card>
          <div className="mt-6">
            <Alert tipo="info">
              <strong>Critério de cálculo (provisório):</strong> CO₂ evitado = soma das toneladas declaradas nos créditos com status Validado ou Vendido, sem fatores de conversão. Ver <code>docs/criterios-co2.md</code>.
            </Alert>
          </div>
        </>
      )}
    </>
  )
}
