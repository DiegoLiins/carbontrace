import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Abas, Alert, Button, Card, Carregando, Field, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { Indicador } from '../components/dashboard/Indicador'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { organizacoesService, projetosService, relatoriosService } from '../services'
import type { FiltrosRelatorio } from '../types'
import { inteiro, moeda, numero, status as rotulo, tipoProjeto, TIPOS_PROJETO, toneladas } from '../utils/format'

type Visao = 'projeto' | 'mes' | 'tipo' | 'monitoramentos'
const SITUACOES = ['PENDENTE_VALIDACAO', 'VALIDADO', 'REPROVADO', 'CANCELADO']
const STATUS_PROJETO = ['EM_ANALISE', 'AGUARDANDO_CERTIFICACAO', 'APROVADO', 'REJEITADO', 'SUSPENSO']
const limpo = (f: FiltrosRelatorio) => Object.fromEntries(Object.entries(f).filter(([, v]) => v !== '' && v !== undefined)) as FiltrosRelatorio
const nome = (s: string) => s.replace('[FICTÍCIO] ', '')

export default function Relatorios() {
  const { tem } = useAuth()
  const [rascunho, setRascunho] = useState<FiltrosRelatorio>({})
  const [filtros, setFiltros] = useState<FiltrosRelatorio>({})
  const [visao, setVisao] = useState<Visao>('projeto')
  const r = useApi(`ambiental-${JSON.stringify(filtros)}`, () => relatoriosService.ambiental(filtros))
  const projetos = useApi('rel-projetos', () => projetosService.listar())
  const certificadoras = useApi('rel-cert', () => organizacoesService.certificadoras())
  const empresas = useApi('rel-empresas', () => (tem('ADMINISTRADOR', 'AUDITOR') ? organizacoesService.empresasAtivas() : Promise.resolve([])))
  const muda = (campo: keyof FiltrosRelatorio, numerico = false) => (e: { target: { value: string } }) =>
    setRascunho({ ...rascunho, [campo]: e.target.value === '' ? undefined : numerico ? Number(e.target.value) : e.target.value })
  const t = r.dados?.totais

  return (
    <>
      <PageHeader titulo="Relatórios ambientais" subtitulo="Créditos, CO₂ evitado e vendas calculados no MySQL, com filtros. Créditos = lotes; tCO₂e = toneladas de CO₂ equivalente; R$ só nas vendas."
        acoes={<Button variant="secondary" onClick={() => relatoriosService.baixarCsv(filtros)}>Baixar CSV (por projeto)</Button>} />

      <Card title="Filtros" className="mb-6">
        <form className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4" onSubmit={(e) => { e.preventDefault(); setFiltros(limpo(rascunho)) }}>
          <Field label="Início do período"><input className="input" type="date" value={rascunho.data_inicio ?? ''} onChange={muda('data_inicio')} /></Field>
          <Field label="Fim do período"><input className="input" type="date" value={rascunho.data_fim ?? ''} onChange={muda('data_fim')} /></Field>
          <Field label="Projeto">
            <select className="input" value={rascunho.id_projeto ?? ''} onChange={muda('id_projeto', true)}>
              <option value="">Todos</option>
              {(projetos.dados ?? []).map((p) => <option key={p.id_projeto} value={p.id_projeto}>{nome(p.nome)}</option>)}
            </select>
          </Field>
          <Field label="Tipo de projeto">
            <select className="input" value={rascunho.tipo ?? ''} onChange={muda('tipo')}>
              <option value="">Todos</option>
              {Object.entries(TIPOS_PROJETO).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </Field>
          <Field label="Situação do projeto">
            <select className="input" value={rascunho.status_projeto ?? ''} onChange={muda('status_projeto')}>
              <option value="">Todas</option>
              {STATUS_PROJETO.map((s) => <option key={s} value={s}>{rotulo(s)}</option>)}
            </select>
          </Field>
          <Field label="Situação do crédito">
            <select className="input" value={rascunho.situacao ?? ''} onChange={muda('situacao')}>
              <option value="">Todas</option>
              {SITUACOES.map((s) => <option key={s} value={s}>{rotulo(s)}</option>)}
            </select>
          </Field>
          <Field label="Origem do crédito">
            <select className="input" value={rascunho.origem ?? ''} onChange={muda('origem')}>
              <option value="">Todas</option>
              <option value="APROVACAO_PROJETO">Aprovação do projeto</option>
              <option value="MONITORAMENTO">Monitoramento</option>
            </select>
          </Field>
          <Field label="Certificadora">
            <select className="input" value={rascunho.id_certificadora ?? ''} onChange={muda('id_certificadora', true)}>
              <option value="">Todas</option>
              {(certificadoras.dados ?? []).map((c) => <option key={c.id_certificadora} value={c.id_certificadora}>{nome(c.nome)}</option>)}
            </select>
          </Field>
          {tem('ADMINISTRADOR', 'AUDITOR') && (
            <Field label="Empresa">
              <select className="input" value={rascunho.id_empresa ?? ''} onChange={muda('id_empresa', true)}>
                <option value="">Todas</option>
                {(empresas.dados ?? []).map((e) => <option key={e.id_empresa} value={e.id_empresa}>{nome(e.razao_social)}</option>)}
              </select>
            </Field>
          )}
          <div className="flex items-end gap-2">
            <Button type="submit">Aplicar</Button>
            <Button type="button" variant="secondary" onClick={() => { setRascunho({}); setFiltros({}) }}>Limpar</Button>
          </div>
        </form>
        <p className="mt-3 text-xs text-slate-500">Período: créditos pela data de emissão, vendas pela data da transação e medições pela data do registro.</p>
      </Card>

      {r.erro && <div className="mb-4"><Alert>{r.erro}</Alert></div>}
      {r.carregando || !t ? <Carregando /> : (
        <>
          <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Indicador titulo="Créditos gerados" valor={inteiro(t.creditos)} unidade="lotes" secundario={`${toneladas(t.gerado_tco2e)} · ${toneladas(t.pendente_tco2e)} aguardando validação`} icone="moeda" tom="slate" />
            <Indicador titulo="CO₂ evitado" valor={numero(t.co2_evitado_tco2e)} unidade="tCO₂e" icone="globo" tom="verde" ajuda="tCO₂e dos créditos validados pelo Auditor e não cancelados." />
            <Indicador titulo="Comercializado" valor={numero(t.comercializado_tco2e)} unidade="tCO₂e" secundario={moeda(t.valor_comercializado)} icone="setas" tom="azul" />
            <Indicador titulo="Transações" valor={inteiro(t.transacoes)} unidade="compras concluídas" icone="setas" tom="violeta" />
          </div>
          <Abas ativa={visao} onTrocar={setVisao} abas={[{ id: 'projeto', rotulo: 'Por projeto' }, { id: 'mes', rotulo: 'Por mês' }, { id: 'tipo', rotulo: 'Por tipo' }, { id: 'monitoramentos', rotulo: 'Medições dos monitoramentos' }]} />
          {visao === 'projeto' && <PorProjeto linhas={r.dados!.por_projeto} />}
          {visao === 'mes' && <Agrupado titulo="Por mês" chave="Mês" linhas={r.dados!.por_mes.map((m) => ({ ...m, rotulo: m.mes }))} />}
          {visao === 'tipo' && <Agrupado titulo="Por tipo de projeto" chave="Tipo" linhas={r.dados!.por_tipo.map((m) => ({ ...m, rotulo: tipoProjeto(m.tipo) }))} />}
          {visao === 'monitoramentos' && (
            <Card title="Medições de monitoramentos aprovados (tCO₂e)" subtitle="Só para consulta: o CO₂ evitado considera os créditos validados, não estas medições.">
              {!r.dados!.monitoramentos.length ? <Vazio>Nenhuma medição no filtro.</Vazio> : (
                <Tabela colunas={['Projeto', 'Monitoramentos', 'Emissões', 'Reduções', 'Remoções', 'Saldo líquido']}>
                  {r.dados!.monitoramentos.map((m) => (
                    <tr key={m.id_projeto}>
                      <td className="td pl-5"><Link className="text-brand-700 hover:underline" to={`/projetos/${m.id_projeto}`}>{m.nome}</Link></td>
                      <td className="td">{inteiro(m.monitoramentos)}</td>
                      <td className="td">{toneladas(m.emissao_tco2e)}</td>
                      <td className="td">{toneladas(m.reducao_tco2e)}</td>
                      <td className="td">{toneladas(m.remocao_tco2e)}</td>
                      <td className="td pr-5 font-medium">{toneladas(m.saldo_liquido_tco2e)}</td>
                    </tr>
                  ))}
                </Tabela>
              )}
            </Card>
          )}
        </>
      )}
    </>
  )
}

function PorProjeto({ linhas }: { linhas: import('../types').LinhaRelatorio[] }) {
  if (!linhas.length) return <Vazio>Nenhum projeto no filtro.</Vazio>
  const grafico = linhas.filter((l) => Number(l.gerado_tco2e) > 0 || Number(l.comercializado_tco2e) > 0)
    .map((l) => ({ nome: nome(l.nome), validado: Number(l.validado_tco2e), pendente: Number(l.pendente_tco2e), comercializado: Number(l.comercializado_tco2e) }))
  return (
    <>
      {grafico.length > 0 && (
        <Card title="CO₂ evitado, pendente e comercializado por projeto (tCO₂e)" className="mb-6">
          <div className="h-72">
            <ResponsiveContainer>
              <BarChart data={grafico}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="nome" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip formatter={(v) => toneladas(Number(v))} />
                <Legend />
                <Bar dataKey="validado" name="Validado (CO₂ evitado)" fill="#059669" />
                <Bar dataKey="pendente" name="Aguardando validação" fill="#f59e0b" />
                <Bar dataKey="comercializado" name="Comercializado" fill="#0284c7" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      )}
      <Card title="Por projeto">
        <Tabela colunas={['Projeto', 'Empresa', 'Certificadora', 'Situação', 'Lotes', 'Gerado', 'CO₂ evitado', 'Comercializado', 'Valor']}>
          {linhas.map((l) => (
            <tr key={l.id_projeto}>
              <td className="td pl-5"><Link className="text-brand-700 hover:underline" to={`/projetos/${l.id_projeto}`}>{l.nome}</Link>
                <p className="text-xs text-slate-500">{tipoProjeto(l.tipo)}</p></td>
              <td className="td text-sm">{l.empresa}</td>
              <td className="td text-sm">{l.certificadora ?? '—'}</td>
              <td className="td"><StatusBadge valor={l.status} /></td>
              <td className="td">{inteiro(l.creditos)}</td>
              <td className="td">{toneladas(l.gerado_tco2e)}</td>
              <td className="td">{toneladas(l.validado_tco2e)}</td>
              <td className="td">{toneladas(l.comercializado_tco2e)}</td>
              <td className="td pr-5">{moeda(l.valor_comercializado)}</td>
            </tr>
          ))}
        </Tabela>
      </Card>
    </>
  )
}

function Agrupado({ titulo, chave, linhas }: { titulo: string; chave: string; linhas: (import('../types').Agregado & { rotulo: string })[] }) {
  if (!linhas.length) return <Vazio>Nenhum dado no filtro.</Vazio>
  return (
    <Card title={titulo}>
      <Tabela colunas={[chave, 'Lotes', 'Gerado', 'CO₂ evitado', 'Aguardando validação', 'Reprovado/cancelado', 'Comercializado', 'Transações', 'Valor']}>
        {linhas.map((l) => (
          <tr key={l.rotulo}>
            <td className="td pl-5">{l.rotulo}</td>
            <td className="td">{inteiro(l.creditos)}</td>
            <td className="td">{toneladas(l.gerado_tco2e)}</td>
            <td className="td">{toneladas(l.validado_tco2e)}</td>
            <td className="td">{toneladas(l.pendente_tco2e)}</td>
            <td className="td">{toneladas(Number(l.reprovado_tco2e) + Number(l.cancelado_tco2e))}</td>
            <td className="td">{toneladas(l.comercializado_tco2e)}</td>
            <td className="td">{inteiro(l.transacoes)}</td>
            <td className="td pr-5">{moeda(l.valor_comercializado)}</td>
          </tr>
        ))}
      </Tabela>
    </Card>
  )
}
