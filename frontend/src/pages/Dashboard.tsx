import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Alert, Badge, ButtonLink, Card, Carregando, Icone, PageHeader, Stat, Tabela, Vazio, type NomeIcone } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { relatoriosService } from '../services/relatorios'
import { dataHora, moeda, numero, PERFIS, STATUS_CREDITO, TIPOS, toneladas } from '../utils/format'
import type { Perfil, StatusCredito } from '../types'

const CORES_STATUS: Record<StatusCredito, string> = { PENDENTE: '#f59e0b', VALIDADO: '#10b981', REJEITADO: '#f43f5e', VENDIDO: '#0ea5e9' }
const CORES = ['#059669', '#0ea5e9', '#f59e0b', '#8b5cf6', '#f43f5e', '#14b8a6', '#64748b']

const ATALHOS: Record<Perfil, { to: string; label: string; icone: NomeIcone }[]> = {
  ADMIN: [{ to: '/usuarios', label: 'Gerenciar usuários', icone: 'usuarios' }, { to: '/integridade', label: 'Histórico de integridade', icone: 'cadeia' }],
  VENDEDOR: [{ to: '/projetos/novo', label: 'Cadastrar projeto', icone: 'mais' }, { to: '/creditos', label: 'Meus créditos', icone: 'moeda' }],
  COMPRADOR: [{ to: '/mercado', label: 'Explorar marketplace', icone: 'loja' }, { to: '/transacoes', label: 'Minhas compras', icone: 'setas' }],
  AUDITOR: [{ to: '/auditoria', label: 'Validar créditos pendentes', icone: 'escudo' }, { to: '/integridade', label: 'Cadeia de HASH', icone: 'cadeia' }],
}

export default function Dashboard() {
  const { usuario } = useAuth()
  const { dados: d, erro } = useApi('dashboard', relatoriosService.dashboard)
  if (erro) return <Alert>{erro}</Alert>
  if (!d || !usuario) return <Carregando />

  const status = (Object.keys(d.creditos_por_status) as StatusCredito[])
    .map((s) => ({ nome: STATUS_CREDITO[s], valor: d.creditos_por_status[s], cor: CORES_STATUS[s] }))
    .filter((s) => s.valor > 0)
  const tipos = d.toneladas_por_tipo.map((t) => ({ nome: TIPOS[t.tipo], toneladas: t.toneladas }))

  return (
    <>
      <PageHeader titulo={`Olá, ${usuario.nome.replace('[FICTÍCIO] ', '')}`} subtitulo="Visão consolidada do mercado de créditos de carbono na plataforma."
        etiqueta={<Badge valor={usuario.perfil}>{PERFIS[usuario.perfil]}</Badge>}
        acoes={ATALHOS[usuario.perfil].map((a) => (
          <ButtonLink key={a.to} to={a.to} variant="secondary"><Icone nome={a.icone} className="h-4 w-4" />{a.label}</ButtonLink>
        ))} />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="CO₂ evitado (validado)" valor={toneladas(d.toneladas_validadas)} detalhe={`${toneladas(d.toneladas_pendentes)} aguardando validação`} icone="globo" />
        <Stat label="CO₂ comercializado" valor={toneladas(d.toneladas_vendidas)} detalhe={`${d.total_transacoes} transações`} icone="setas" tom="azul" />
        <Stat label="Volume financeiro" valor={moeda(d.volume_financeiro)} detalhe="Soma das transações concluídas" icone="moeda" tom="ambar" />
        <Stat label="Projetos" valor={d.total_projetos} detalhe={`${d.projetos_ativos} ativos · ${d.total_creditos} créditos`} icone="folha" tom="violeta" />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card title="Transações por mês" subtitle="Toneladas negociadas e valor (R$)" className="lg:col-span-2">
          {d.transacoes_por_mes.length === 0 ? <Vazio icone="setas">Nenhuma transação registrada.</Vazio> : (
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
          {status.length === 0 ? <Vazio icone="moeda">Nenhum crédito gerado.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={status} dataKey="valor" nameKey="nome" innerRadius={55} outerRadius={90} paddingAngle={2}>
                  {status.map((s) => <Cell key={s.nome} fill={s.cor} />)}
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
                <Bar dataKey="toneladas" name="tCO₂e" radius={[6, 6, 0, 0]}>
                  {tipos.map((_, i) => <Cell key={i} fill={CORES[i % CORES.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
        <Card title="Integridade" subtitle="Última auditoria de HASH">
          {d.ultima_auditoria ? (
            <div className="space-y-3 text-sm">
              <div className={`flex items-center gap-3 rounded-xl p-4 ${d.ultima_auditoria.integro ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800'}`}>
                <Icone nome={d.ultima_auditoria.integro ? 'escudo' : 'alerta'} className="h-8 w-8" />
                <div>
                  <p className="font-semibold">{d.ultima_auditoria.integro ? 'Base íntegra' : 'Divergências encontradas'}</p>
                  <p className="text-xs">{d.ultima_auditoria.registros_integros}/{d.ultima_auditoria.total_registros} registros íntegros</p>
                </div>
              </div>
              <p className="text-xs text-slate-500">{dataHora(d.ultima_auditoria.criado_em)} · {d.ultima_auditoria.executor.nome}</p>
            </div>
          ) : <Vazio icone="escudo">Nenhuma auditoria executada.</Vazio>}
        </Card>
      </div>

      <Card title="Últimas transações" className="mt-6" actions={<Link to="/transacoes" className="text-sm font-medium text-brand-700 hover:underline">Ver todas</Link>}>
        {d.ultimas_transacoes.length === 0 ? <Vazio icone="setas">Nenhuma transação.</Vazio> : (
          <Tabela colunas={['Data', 'Crédito', 'Vendedor', 'Comprador', 'Toneladas', 'Valor']}>
            {d.ultimas_transacoes.map((t) => (
              <tr key={t.id} className="hover:bg-slate-50">
                <td className="td pl-5 whitespace-nowrap">{dataHora(t.criado_em)}</td>
                <td className="td"><Link to={`/creditos/${t.credito.id}`} className="font-mono text-xs text-brand-700 hover:underline">{t.credito.codigo_serial}</Link></td>
                <td className="td">{t.vendedor.nome}</td>
                <td className="td">{t.comprador.nome}</td>
                <td className="td">{toneladas(t.toneladas_co2)}</td>
                <td className="td pr-5 font-semibold">{moeda(t.valor_total)}</td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
    </>
  )
}
