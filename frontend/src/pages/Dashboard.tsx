import { useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, ComposedChart, Legend, Line, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Alert, Badge, ButtonLink, Card, Carregando, Icone, PageHeader, Vazio, type NomeIcone } from '../components/ui'
import { AlternarUnidade, type Unidade } from '../components/dashboard/AlternarUnidade'
import { Indicador } from '../components/dashboard/Indicador'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { relatoriosService, transacoesService } from '../services'
import { resumoCompras } from '../utils/compras'
import type { Perfil } from '../types'
import { MODO_DEMONSTRACAO } from '../utils/ambiente'
import { inteiro, moeda, numero, PERFIS, status as rotulo, tipoProjeto, toneladas } from '../utils/format'

const CORES_SITUACAO: Record<string, string> = { PENDENTE_VALIDACAO: '#f59e0b', VALIDADO: '#10b981', REPROVADO: '#f43f5e', CANCELADO: '#64748b' }
const CORES = ['#059669', '#0ea5e9', '#f59e0b', '#8b5cf6', '#f43f5e', '#14b8a6', '#64748b']
const CORES_PROJETO: Record<string, string> = { EM_ANALISE: '#f59e0b', AGUARDANDO_CERTIFICACAO: '#fbbf24', APROVADO: '#10b981', REJEITADO: '#f43f5e', SUSPENSO: '#64748b' }
const rotuloMes = (m: string) => { const [a, mm] = m.split('-'); return `${mm}/${a.slice(2)}` }
const n = (v: string | number) => Number(v)

const ATALHOS: Record<Perfil, { to: string; label: string; icone: NomeIcone }[]> = {
  ADMINISTRADOR: [{ to: '/empresas', label: 'Aprovar empresas', icone: 'loja' }, { to: '/usuarios', label: 'Gerenciar usuários', icone: 'usuarios' }],
  VENDEDOR: [{ to: '/projetos/novo', label: 'Cadastrar projeto', icone: 'mais' }, { to: '/creditos', label: 'Minha carteira', icone: 'moeda' }],
  COMPRADOR: [{ to: '/comprar', label: 'Comprar créditos', icone: 'loja' }, { to: '/minhas-compras', label: 'Minhas compras', icone: 'documento' }],
  AUDITOR: [{ to: '/auditoria', label: 'Transações pendentes', icone: 'escudo' }, { to: '/integridade', label: 'Cadeia de HASH', icone: 'cadeia' }],
  CERTIFICADORA: [{ to: '/certificacao', label: 'Projetos e monitoramentos', icone: 'check' }],
}

function Secao({ titulo, descricao }: { titulo: string; descricao: string }) {
  return (
    <div className="mb-3 mt-8">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">{titulo}</h2>
      <p className="text-xs text-slate-500">{descricao}</p>
    </div>
  )
}

function ResumoComprador() {
  const { dados, erro } = useApi('dashboard-compras', () => transacoesService.listar(undefined, 'compras'))
  if (erro) return <Alert>{erro}</Alert>
  if (!dados) return <Carregando />
  const r = resumoCompras(dados)
  return (
    <>
      <Secao titulo="Minhas compras" descricao="Totais da sua empresa: só entram compras concluídas (aprovadas pelo Auditor)." />
      <div className="mb-2 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Indicador titulo="Compras concluídas" valor={inteiro(r.concluidas)} unidade="compras" icone="check" />
        <Indicador titulo="CO₂ compensado" valor={numero(r.tco2e)} unidade="tCO₂e" tom="azul" icone="folha" ajuda="Soma das toneladas das compras concluídas." />
        <Indicador titulo="Valor investido" valor={moeda(r.valor)} unidade="" tom="violeta" icone="moeda" />
        <Indicador titulo="Em auditoria" valor={inteiro(r.pendentes)} unidade="pedidos" tom="ambar" icone="relogio" ajuda="Pedidos aguardando a aprovação do Auditor." />
      </div>
    </>
  )
}

export default function Dashboard() {
  const { usuario } = useAuth()
  const { dados: d, erro } = useApi('dashboard', relatoriosService.dashboard)
  const [unidadeStatus, setUnidadeStatus] = useState<Unidade>('creditos')
  const [unidadeTipo, setUnidadeTipo] = useState<Unidade>('toneladas')

  if (erro) return <Alert>{erro}</Alert>
  if (!d || !usuario) return <Carregando />

  const valor = (u: Unidade, p: { creditos: number; tco2e: string }) => (u === 'creditos' ? p.creditos : n(p.tco2e))
  const status = d.creditos.por_situacao.map((s) => ({ nome: rotulo(s.situacao), valor: valor(unidadeStatus, s), cor: CORES_SITUACAO[s.situacao] ?? '#94a3b8' })).filter((s) => s.valor > 0)
  const tipos = d.por_tipo_projeto.map((t) => ({ nome: tipoProjeto(t.tipo), valor: valor(unidadeTipo, t) }))
  const projetos = Object.entries(d.projetos.por_status).map(([s, q]) => ({ nome: rotulo(s), valor: q, cor: CORES_PROJETO[s] ?? '#94a3b8' }))
  const emissoes = d.evolucao_emissoes.map((m) => ({ rotulo: rotuloMes(m.mes), creditos: m.creditos, tco2e: n(m.tco2e) }))
  const transacoes = d.evolucao_transacoes.map((m) => ({ rotulo: rotuloMes(m.mes), transacoes: m.transacoes, tco2e: n(m.tco2e) }))
  const funil = [
    { etapa: 'Geradas', toneladas: n(d.creditos.gerados.tco2e), cor: '#a7f3d0' },
    { etapa: 'Validadas', toneladas: n(d.creditos.validados.tco2e), cor: '#10b981' },
    { etapa: 'Disponíveis', toneladas: n(d.creditos.disponiveis.tco2e), cor: '#14b8a6' },
    { etapa: 'Em anúncios', toneladas: n(d.creditos.anunciados.tco2e), cor: '#5eead4' },
    { etapa: 'Comercializadas', toneladas: n(d.creditos.comercializados.tco2e), cor: '#0ea5e9' },
  ]
  const formatar = (u: Unidade) => (v: unknown) => (u === 'creditos' ? `${inteiro(Number(v))} créditos` : toneladas(Number(v)))

  return (
    <>
      <PageHeader titulo={`Olá, ${usuario.nome.replace('[FICTÍCIO] ', '')}`} subtitulo="Indicadores consolidados da plataforma: projetos, créditos de carbono, transações e toneladas de CO₂ equivalente."
        etiqueta={<><Badge valor={usuario.perfil}>{PERFIS[usuario.perfil]}</Badge>{MODO_DEMONSTRACAO && <Badge valor="FICTICIO">Dados demonstrativos</Badge>}</>}
        acoes={ATALHOS[usuario.perfil].map((a) => (
          <ButtonLink key={a.to} to={a.to} variant="secondary"><Icone nome={a.icone} className="h-4 w-4" />{a.label}</ButtonLink>
        ))} />

      {usuario.perfil === 'COMPRADOR' && <div className="mb-6"><ResumoComprador /></div>}

      <Alert tipo="info">
        <strong>Créditos ≠ toneladas.</strong> Cada <strong>crédito</strong> é um lote emitido para um projeto (na aprovação do projeto ou de um monitoramento), com sua própria quantidade de <strong>tCO₂e</strong>, que pode ser vendida em partes. Por isso, os indicadores mostram separadamente a <em>quantidade de lotes</em> e a <em>soma de toneladas</em>.
      </Alert>

      <Secao titulo="Projetos ambientais" descricao="Projetos são certificados por uma certificadora antes de emitir créditos." />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Indicador titulo="Total de projetos" valor={inteiro(d.projetos.total)} unidade="projetos" icone="folha" />
        <Indicador titulo="Projetos pendentes" valor={inteiro(d.projetos.pendentes)} unidade="projetos" tom="ambar" icone="relogio"
          ajuda="Projetos Em análise ou Aguardando certificação." />
        <Indicador titulo="Aprovados" valor={inteiro(d.projetos.aprovados)} unidade="projetos" tom="verde" icone="check"
          ajuda="Projetos aprovados pela certificadora." secundario={d.projetos.suspensos ? `${inteiro(d.projetos.suspensos)} suspensos à parte` : undefined} />
        <Indicador titulo="Rejeitados" valor={inteiro(d.projetos.rejeitados)} unidade="projetos" tom="slate" icone="folha" ajuda="Projetos rejeitados pela certificadora." />
      </div>

      <Secao titulo="Créditos de carbono e tCO₂e" descricao="Quantidade de lotes de crédito e, abaixo, a soma das toneladas de CO₂e correspondentes." />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <Indicador titulo="Créditos gerados" valor={inteiro(d.creditos.gerados.creditos)} unidade="lotes" secundario={`${toneladas(d.creditos.gerados.tco2e)} emitidas, em qualquer situação`} icone="moeda" tom="slate"
          ajuda="Todos os créditos emitidos: aguardando validação, validados, reprovados e cancelados." />
        <Indicador titulo="Créditos disponíveis" valor={inteiro(d.creditos.disponiveis.creditos)} unidade="lotes" secundario={`${toneladas(d.creditos.disponiveis.tco2e)} de saldo livre · ${toneladas(d.creditos.anunciados.tco2e)} em anúncios`} icone="loja" tom="teal"
          ajuda="Validados pelo Auditor, não cancelados e com saldo livre em alguma carteira." />
        <Indicador titulo="Créditos comercializados" valor={inteiro(d.creditos.comercializados.creditos)} unidade="lotes" secundario={`${toneladas(d.creditos.comercializados.tco2e)} em compras concluídas · ${moeda(d.transacoes.valor_total)}`} icone="setas" tom="azul" />
        <Indicador titulo="Transações" valor={inteiro(d.transacoes.total)} unidade="transações" icone="setas" tom="violeta"
          secundario={`${d.transacoes.por_status.CONCLUIDA ?? 0} concluídas · ${d.transacoes.por_status.PENDENTE ?? 0} pendentes · ${d.transacoes.por_status.CANCELADA ?? 0} canceladas`} />
        <Indicador titulo="CO₂ evitado" valor={numero(d.co2_evitado_tco2e)} unidade="tCO₂e" icone="globo" tom="verde"
          ajuda="Soma das tCO₂e dos créditos validados pelo Auditor e não cancelados, sem fatores de conversão (docs/criterios-co2.md)." />
      </div>

      <Secao titulo="Evolução" descricao="Séries mensais pela data de emissão do crédito e pela data da transação concluída." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Emissão de créditos por mês" subtitle="Barras: lotes emitidos · linha: tCO₂e emitidas">
          {emissoes.length === 0 ? <Vazio icone="moeda">Nenhum crédito emitido.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <ComposedChart data={emissoes}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="rotulo" fontSize={12} />
                <YAxis yAxisId="c" fontSize={12} allowDecimals={false} />
                <YAxis yAxisId="t" orientation="right" fontSize={12} />
                <Tooltip formatter={(v, nome) => (nome === 'Lotes emitidos' ? `${inteiro(Number(v))} lotes` : toneladas(Number(v)))} />
                <Legend />
                <Bar yAxisId="c" dataKey="creditos" name="Lotes emitidos" fill="#a7f3d0" radius={[6, 6, 0, 0]} />
                <Line yAxisId="t" type="monotone" dataKey="tco2e" name="tCO₂e emitidas" stroke="#059669" strokeWidth={2} />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </Card>
        <Card title="Transações concluídas por mês" subtitle="Barras: transações · linha: tCO₂e comercializadas">
          {transacoes.length === 0 ? <Vazio icone="setas">Nenhuma transação concluída.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <ComposedChart data={transacoes}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="rotulo" fontSize={12} />
                <YAxis yAxisId="q" fontSize={12} allowDecimals={false} />
                <YAxis yAxisId="t" orientation="right" fontSize={12} />
                <Tooltip formatter={(v, nome) => (nome === 'Transações' ? `${inteiro(Number(v))} transações` : toneladas(Number(v)))} />
                <Legend />
                <Bar yAxisId="q" dataKey="transacoes" name="Transações" fill="#bae6fd" radius={[6, 6, 0, 0]} />
                <Line yAxisId="t" type="monotone" dataKey="tco2e" name="tCO₂e comercializadas" stroke="#0284c7" strokeWidth={2} />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <Secao titulo="Distribuição" descricao="Use o seletor para alternar entre quantidade de lotes e toneladas de CO₂e: as proporções podem ser bem diferentes." />
      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Projetos por status">
          {projetos.length === 0 ? <Vazio icone="folha">Nenhum projeto.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={projetos} dataKey="valor" nameKey="nome" innerRadius={55} outerRadius={90} paddingAngle={2}>
                  {projetos.map((s) => <Cell key={s.nome} fill={s.cor} />)}
                </Pie>
                <Tooltip formatter={(v) => `${inteiro(Number(v))} projetos`} />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>
        <Card title="Créditos por situação" actions={<AlternarUnidade valor={unidadeStatus} onTrocar={setUnidadeStatus} />}>
          {status.length === 0 ? <Vazio icone="moeda">Nenhum crédito emitido.</Vazio> : (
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
        <Card title="Créditos validados por tipo de projeto" actions={<AlternarUnidade valor={unidadeTipo} onTrocar={setUnidadeTipo} />}>
          {tipos.length === 0 ? <Vazio>Sem créditos emitidos.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={tipos}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="nome" fontSize={11} />
                <YAxis fontSize={12} allowDecimals={unidadeTipo === 'toneladas'} />
                <Tooltip formatter={formatar(unidadeTipo)} />
                <Bar dataKey="valor" name={unidadeTipo === 'creditos' ? 'Lotes' : 'tCO₂e'} radius={[6, 6, 0, 0]}>
                  {tipos.map((_, i) => <Cell key={i} fill={CORES[i % CORES.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <Secao titulo="Comparação" descricao="Comparações em tCO₂e entre etapas do ciclo dos créditos e entre projetos." />
      <div className="grid gap-6 lg:grid-cols-5">
        <Card title="Da emissão à comercialização" subtitle="tCO₂e por etapa" className="lg:col-span-2">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={funil} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
              <XAxis type="number" fontSize={12} />
              <YAxis type="category" dataKey="etapa" fontSize={11} width={110} />
              <Tooltip formatter={(v) => toneladas(Number(v))} />
              <Bar dataKey="toneladas" name="tCO₂e" radius={[0, 6, 6, 0]}>
                {funil.map((f) => <Cell key={f.etapa} fill={f.cor} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>
        <Card title="Projetos com mais CO₂ evitado" subtitle="tCO₂e validadas × comercializadas (até 8 projetos)" className="lg:col-span-3">
          {d.top_projetos.length === 0 ? <Vazio>Sem créditos emitidos.</Vazio> : (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={d.top_projetos.map((p) => ({ nome: p.nome.replace('[FICTÍCIO] ', ''), emitido: n(p.validado_tco2e), comercializado: n(p.comercializado_tco2e) }))}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="nome" fontSize={10} interval={0} angle={-15} textAnchor="end" height={60} />
                <YAxis fontSize={12} />
                <Tooltip formatter={(v) => toneladas(Number(v))} />
                <Legend />
                <Bar dataKey="emitido" name="Validadas" fill="#10b981" radius={[6, 6, 0, 0]} />
                <Bar dataKey="comercializado" name="Comercializadas" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      <p className="mt-6 text-xs text-slate-400">
        Premissas de cálculo: <code>docs/criterios-co2.md</code>. Totais calculados no MySQL pela API (GET /api/dashboard) e conferidos com SQL direto em <code>docs/CONFERENCIA_RELATORIOS.md</code>.
        {MODO_DEMONSTRACAO && ' Valores calculados sobre dados fictícios de demonstração.'}
      </p>
    </>
  )
}
