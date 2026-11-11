import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, ComposedChart, Legend, Line, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Alert, Badge, ButtonLink, Card, Carregando, Icone, PageHeader, Tabela, Vazio, type NomeIcone } from '../components/ui'
import { AlternarUnidade, type Unidade } from '../components/dashboard/AlternarUnidade'
import { Indicador } from '../components/dashboard/Indicador'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { carregarIndicadores } from '../services/dashboard'
import { MODO_DEMONSTRACAO } from '../utils/ambiente'
import { dataHora, moeda, numero, PERFIS, STATUS_CREDITO, TIPOS, toneladas } from '../utils/format'
import type { Perfil, StatusCredito } from '../types'

const CORES_STATUS: Record<StatusCredito, string> = { PENDENTE: '#f59e0b', VALIDADO: '#10b981', VENDIDO: '#0ea5e9', REJEITADO: '#f43f5e' }
const CORES = ['#059669', '#0ea5e9', '#f59e0b', '#8b5cf6', '#f43f5e', '#14b8a6', '#64748b']
const inteiro = new Intl.NumberFormat('pt-BR')
const rotuloMes = (m: string) => { const [a, mm] = m.split('-'); return `${mm}/${a.slice(2)}` }

const ATALHOS: Record<Perfil, { to: string; label: string; icone: NomeIcone }[]> = {
  ADMIN: [{ to: '/usuarios', label: 'Gerenciar usuários', icone: 'usuarios' }, { to: '/integridade', label: 'Histórico de integridade', icone: 'cadeia' }],
  VENDEDOR: [{ to: '/projetos/novo', label: 'Cadastrar projeto', icone: 'mais' }, { to: '/creditos', label: 'Meus créditos', icone: 'moeda' }],
  COMPRADOR: [{ to: '/mercado', label: 'Explorar marketplace', icone: 'loja' }, { to: '/transacoes', label: 'Minhas compras', icone: 'setas' }],
  AUDITOR: [{ to: '/auditoria', label: 'Validar créditos pendentes', icone: 'escudo' }, { to: '/integridade', label: 'Cadeia de HASH', icone: 'cadeia' }],
}

function Secao({ titulo, descricao }: { titulo: string; descricao: string }) {
  return (
    <div className="mb-3 mt-8">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">{titulo}</h2>
      <p className="text-xs text-slate-500">{descricao}</p>
    </div>
  )
}

export default function Dashboard() {
  const { usuario } = useAuth()
  const { dados: d, erro } = useApi('indicadores', carregarIndicadores)
  const [unidadeStatus, setUnidadeStatus] = useState<Unidade>('creditos')
  const [unidadeTipo, setUnidadeTipo] = useState<Unidade>('toneladas')

  if (erro) return <Alert>{erro}</Alert>
  if (!d || !usuario) return <Carregando />

  const status = d.porStatus.map((s) => ({ nome: STATUS_CREDITO[s.status], valor: unidadeStatus === 'creditos' ? s.creditos : s.toneladas, cor: CORES_STATUS[s.status] })).filter((s) => s.valor > 0)
  const tipos = d.porTipo.map((t) => ({ nome: TIPOS[t.tipo], valor: unidadeTipo === 'creditos' ? t.creditosAprovados : t.toneladasEvitadas }))
  const evolucao = d.evolucaoMensal.map((m) => ({ ...m, rotulo: rotuloMes(m.mes) }))
  const funil = [
    { etapa: 'Registradas', toneladas: d.creditos.gerados.toneladas - d.creditos.rejeitados.toneladas, cor: '#94a3b8' },
    { etapa: 'Validadas (evitadas)', toneladas: d.toneladasEvitadas, cor: '#10b981' },
    { etapa: 'Comercializadas', toneladas: d.creditos.comercializados.toneladas, cor: '#0ea5e9' },
  ]
  const formatar = (u: Unidade) => (v: number) => (u === 'creditos' ? `${inteiro.format(v)} créditos` : toneladas(v))

  return (
    <>
      <PageHeader titulo={`Olá, ${usuario.nome.replace('[FICTÍCIO] ', '')}`} subtitulo="Indicadores consolidados da plataforma: projetos, créditos de carbono, transações e toneladas de CO₂ equivalente."
        etiqueta={<><Badge valor={usuario.perfil}>{PERFIS[usuario.perfil]}</Badge>{MODO_DEMONSTRACAO && <Badge valor="FICTICIO">Dados demonstrativos</Badge>}</>}
        acoes={ATALHOS[usuario.perfil].map((a) => (
          <ButtonLink key={a.to} to={a.to} variant="secondary"><Icone nome={a.icone} className="h-4 w-4" />{a.label}</ButtonLink>
        ))} />

      <Alert tipo="info">
        <strong>Créditos ≠ toneladas.</strong> Nesta plataforma, cada <strong>crédito</strong> é um lote registrado por um projeto em um ano de referência, com sua própria quantidade de <strong>tCO₂e</strong>. Por isso, os indicadores mostram separadamente a <em>quantidade de créditos</em> e a <em>soma de toneladas</em>.
      </Alert>

      <Secao titulo="Projetos ambientais" descricao="Contagem de projetos. No modelo atual, quem passa por validação são os créditos; os indicadores de projeto abaixo são derivados dos créditos de cada projeto." />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Indicador titulo="Total de projetos" valor={inteiro.format(d.projetos.total)} unidade="projetos" secundario={`${d.projetos.ativos} ativos`} icone="folha" />
        <Indicador titulo="Aguardando validação" valor={inteiro.format(d.projetos.comCreditosPendentes)} unidade="projetos" tom="ambar" icone="relogio"
          ajuda="Projetos com pelo menos um crédito pendente de validação." />
        <Indicador titulo="Aprovados" valor={inteiro.format(d.projetos.comCreditosAprovados)} unidade="projetos" tom="verde" icone="check"
          ajuda="Projetos com pelo menos um crédito aprovado pelo auditor." />
        <Indicador titulo="Transações" valor={inteiro.format(d.transacoes.quantidade)} unidade="vendas" secundario={`Volume: ${moeda(d.transacoes.volumeFinanceiro)}`} tom="violeta" icone="setas" />
      </div>

      <Secao titulo="Créditos de carbono e tCO₂e" descricao="Quantidade de créditos (lotes) e, abaixo, a soma das toneladas de CO₂e correspondentes." />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Indicador titulo="Créditos gerados" valor={inteiro.format(d.creditos.gerados.creditos)} unidade="créditos" secundario={`${toneladas(d.creditos.gerados.toneladas)} registradas · ${d.creditos.pendentes.creditos} pendentes`} icone="moeda" tom="slate" />
        <Indicador titulo="Créditos disponíveis" valor={inteiro.format(d.creditos.disponiveis.creditos)} unidade="créditos" secundario={`${toneladas(d.creditos.disponiveis.toneladas)} à venda no marketplace`} icone="loja" tom="teal" />
        <Indicador titulo="Créditos comercializados" valor={inteiro.format(d.creditos.comercializados.creditos)} unidade="créditos" secundario={`${toneladas(d.creditos.comercializados.toneladas)} vendidas`} icone="setas" tom="azul" />
        <Indicador titulo="CO₂ evitado" valor={numero(d.toneladasEvitadas)} unidade="tCO₂e" secundario={`em ${d.creditos.aprovados.creditos} créditos aprovados`} icone="globo" tom="verde"
          ajuda="Soma das toneladas declaradas nos créditos validados ou vendidos, sem fatores de conversão (critério provisório)." />
      </div>

      <Secao titulo="Evolução" descricao="Séries mensais pela data de registro (UTC)." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Geração de créditos por mês" subtitle="Barras: quantidade de créditos · linha: tCO₂e registradas">
          {evolucao.length === 0 ? <Vazio icone="moeda">Nenhum crédito registrado.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <ComposedChart data={evolucao}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="rotulo" fontSize={12} />
                <YAxis yAxisId="c" fontSize={12} allowDecimals={false} />
                <YAxis yAxisId="t" orientation="right" fontSize={12} />
                <Tooltip formatter={(v: number, n: string) => (n === 'Créditos gerados' ? `${inteiro.format(v)} créditos` : toneladas(v))} />
                <Legend />
                <Bar yAxisId="c" dataKey="creditosGerados" name="Créditos gerados" fill="#a7f3d0" radius={[6, 6, 0, 0]} />
                <Line yAxisId="t" type="monotone" dataKey="toneladasGeradas" name="tCO₂e registradas" stroke="#059669" strokeWidth={2} />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </Card>
        <Card title="Transações por mês" subtitle="Barras: quantidade de transações · linha: tCO₂e comercializadas">
          {evolucao.every((m) => m.transacoes === 0) ? <Vazio icone="setas">Nenhuma transação registrada.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <ComposedChart data={evolucao}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="rotulo" fontSize={12} />
                <YAxis yAxisId="q" fontSize={12} allowDecimals={false} />
                <YAxis yAxisId="t" orientation="right" fontSize={12} />
                <Tooltip formatter={(v: number, n: string) => (n === 'Transações' ? `${inteiro.format(v)} transações` : toneladas(v))} />
                <Legend />
                <Bar yAxisId="q" dataKey="transacoes" name="Transações" fill="#bae6fd" radius={[6, 6, 0, 0]} />
                <Line yAxisId="t" type="monotone" dataKey="toneladasComercializadas" name="tCO₂e comercializadas" stroke="#0284c7" strokeWidth={2} />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <Secao titulo="Distribuição" descricao="Use o seletor para alternar entre quantidade de créditos e toneladas de CO₂e: as proporções podem ser bem diferentes." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Créditos por status" actions={<AlternarUnidade valor={unidadeStatus} onTrocar={setUnidadeStatus} />}>
          {status.length === 0 ? <Vazio icone="moeda">Nenhum crédito gerado.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={status} dataKey="valor" nameKey="nome" innerRadius={55} outerRadius={90} paddingAngle={2}>
                  {status.map((s) => <Cell key={s.nome} fill={s.cor} />)}
                </Pie>
                <Tooltip formatter={formatar(unidadeStatus)} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>
        <Card title="Créditos aprovados por tipo de projeto" actions={<AlternarUnidade valor={unidadeTipo} onTrocar={setUnidadeTipo} />}>
          {tipos.length === 0 ? <Vazio>Sem créditos aprovados.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={tipos}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="nome" fontSize={11} />
                <YAxis fontSize={12} allowDecimals={unidadeTipo === 'toneladas'} />
                <Tooltip formatter={formatar(unidadeTipo)} />
                <Bar dataKey="valor" name={unidadeTipo === 'creditos' ? 'Créditos' : 'tCO₂e'} radius={[6, 6, 0, 0]}>
                  {tipos.map((_, i) => <Cell key={i} fill={CORES[i % CORES.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <Secao titulo="Comparação" descricao="Comparações em tCO₂e entre as etapas do ciclo dos créditos e entre projetos." />
      <div className="grid gap-6 lg:grid-cols-5">
        <Card title="Do registro à comercialização" subtitle="tCO₂e por etapa (créditos rejeitados excluídos)" className="lg:col-span-2">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={funil} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
              <XAxis type="number" fontSize={12} />
              <YAxis type="category" dataKey="etapa" fontSize={11} width={120} />
              <Tooltip formatter={(v: number) => toneladas(v)} />
              <Bar dataKey="toneladas" name="tCO₂e" radius={[0, 6, 6, 0]}>
                {funil.map((f) => <Cell key={f.etapa} fill={f.cor} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>
        <Card title="Projetos com mais CO₂ evitado" subtitle="tCO₂e validadas × comercializadas (até 8 projetos)" className="lg:col-span-3">
          {d.porProjeto.length === 0 ? <Vazio>Sem créditos aprovados.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={d.porProjeto.map((p) => ({ ...p, nome: p.projeto.replace('[FICTÍCIO] ', '') }))}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="nome" fontSize={10} interval={0} angle={-15} textAnchor="end" height={60} />
                <YAxis fontSize={12} />
                <Tooltip formatter={(v: number) => toneladas(v)} />
                <Legend />
                <Bar dataKey="toneladasEvitadas" name="Evitadas (validadas)" fill="#10b981" radius={[6, 6, 0, 0]} />
                <Bar dataKey="toneladasComercializadas" name="Comercializadas" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-3">
        <Card title="Últimas transações" className="lg:col-span-2" actions={<Link to="/transacoes" className="text-sm font-medium text-brand-700 hover:underline">Ver todas</Link>}>
          {d.ultimasTransacoes.length === 0 ? <Vazio icone="setas">Nenhuma transação.</Vazio> : (
            <Tabela colunas={['Data', 'Crédito', 'Comprador', 'tCO₂e', 'Valor']}>
              {d.ultimasTransacoes.map((t) => (
                <tr key={t.id} className="hover:bg-slate-50">
                  <td className="td pl-5 whitespace-nowrap">{dataHora(t.criado_em)}</td>
                  <td className="td"><Link to={`/creditos/${t.credito.id}`} className="font-mono text-xs text-brand-700 hover:underline">{t.credito.codigo_serial}</Link></td>
                  <td className="td">{t.comprador.nome}</td>
                  <td className="td whitespace-nowrap">{toneladas(t.toneladas_co2)}</td>
                  <td className="td pr-5 font-semibold">{moeda(t.valor_total)}</td>
                </tr>
              ))}
            </Tabela>
          )}
        </Card>
        <Card title="Integridade" subtitle="Última auditoria de HASH">
          {d.ultimaAuditoria ? (
            <div className="space-y-3 text-sm">
              <div className={`flex items-center gap-3 rounded-xl p-4 ${d.ultimaAuditoria.integro ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800'}`}>
                <Icone nome={d.ultimaAuditoria.integro ? 'escudo' : 'alerta'} className="h-8 w-8" />
                <div>
                  <p className="font-semibold">{d.ultimaAuditoria.integro ? 'Base íntegra' : 'Divergências encontradas'}</p>
                  <p className="text-xs">{d.ultimaAuditoria.registros_integros}/{d.ultimaAuditoria.total_registros} registros íntegros</p>
                </div>
              </div>
              <p className="text-xs text-slate-500">{dataHora(d.ultimaAuditoria.criado_em)} · {d.ultimaAuditoria.executor.nome}</p>
            </div>
          ) : <Vazio icone="escudo">Nenhuma auditoria executada.</Vazio>}
        </Card>
      </div>

      <p className="mt-6 text-xs text-slate-400">
        Premissas de cálculo: <code>docs/criterios-co2.md</code> (seção “Indicadores do dashboard”). Atualizado em {dataHora(d.geradoEm)}.
        {MODO_DEMONSTRACAO && ' Valores calculados sobre dados fictícios de demonstração.'}
      </p>
    </>
  )
}
