import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Alert, Button, Card, Carregando, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { relatoriosService } from '../services'
import { inteiro, tipoProjeto, toneladas } from '../utils/format'

export default function Relatorios() {
  const r = useApi('co2', relatoriosService.co2)
  const linhas = r.dados ?? []
  const totalEmitido = linhas.reduce((s, l) => s + Number(l.emitido_tco2e), 0)
  const totalVendido = linhas.reduce((s, l) => s + Number(l.comercializado_tco2e), 0)
  const grafico = linhas.filter((l) => Number(l.emitido_tco2e) > 0).map((l) => ({
    nome: l.nome.replace('[FICTÍCIO] ', ''), emitido: Number(l.emitido_tco2e), comercializado: Number(l.comercializado_tco2e),
  }))
  return (
    <>
      <PageHeader titulo="Relatórios ambientais" subtitulo="tCO₂e emitidas em créditos ativos e tCO₂e comercializadas em transações concluídas, por projeto."
        acoes={<Button variant="secondary" onClick={() => relatoriosService.baixarCsv()}>Baixar CSV</Button>} />
      <div className="mb-6"><Alert tipo="info">Premissa: 1 tCO₂e emitida = 1 tonelada de CO₂ equivalente evitada ou removida, conforme certificada. Não há fatores de conversão adicionais (veja docs/criterios-co2.md).</Alert></div>
      {r.erro && <Alert>{r.erro}</Alert>}
      {r.carregando ? <Carregando /> : !linhas.length ? <Vazio>Sem dados.</Vazio> : (
        <>
          <Card title="Emitido × comercializado por projeto (tCO₂e)" subtitle={`Total emitido: ${toneladas(totalEmitido)} · comercializado: ${toneladas(totalVendido)}`} className="mb-6">
            <div className="h-72">
              <ResponsiveContainer>
                <BarChart data={grafico}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="nome" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => toneladas(Number(v))} />
                  <Legend />
                  <Bar dataKey="emitido" name="Emitido" fill="#059669" />
                  <Bar dataKey="comercializado" name="Comercializado" fill="#0284c7" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
          <Card title="Por projeto">
            <Tabela colunas={['Projeto', 'Tipo', 'Status', 'Lotes de crédito', 'Emitido', 'Comercializado']}>
              {linhas.map((l) => (
                <tr key={l.id_projeto}>
                  <td className="td pl-5"><Link className="text-brand-700 hover:underline" to={`/projetos/${l.id_projeto}`}>{l.nome}</Link></td>
                  <td className="td">{tipoProjeto(l.tipo)}</td>
                  <td className="td"><StatusBadge valor={l.status} /></td>
                  <td className="td">{inteiro(l.creditos)}</td>
                  <td className="td">{toneladas(l.emitido_tco2e)}</td>
                  <td className="td pr-5">{toneladas(l.comercializado_tco2e)}</td>
                </tr>
              ))}
            </Tabela>
          </Card>
        </>
      )}
    </>
  )
}
