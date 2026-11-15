import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert, Button, ButtonLink, Card, Carregando, Dados, Field, Modal, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService, projetosService } from '../services'
import type { Monitoramento, UsuarioResumo } from '../types'
import { PERFIS, data, dataHora, hoje, numero, status, tipoProjeto, toneladas } from '../utils/format'

const EVENTOS: Record<string, string> = {
  CRIAR_PROJETO: 'Projeto cadastrado', ATUALIZAR_PROJETO: 'Projeto editado', ENVIAR_CERTIFICACAO: 'Enviado para certificação',
  CERTIFICAR_PROJETO: 'Avaliado pela certificadora', ALTERAR_SITUACAO_PROJETO: 'Situação alterada pelo administrador',
  CRIAR_MONITORAMENTO: 'Monitoramento aberto', CONCLUIR_MONITORAMENTO: 'Monitoramento concluído',
  CERTIFICAR_MONITORAMENTO: 'Monitoramento avaliado', ADICIONAR_EVIDENCIA: 'Evidência adicionada',
}

export default function ProjetoDetalhes() {
  const id = Number(useParams().id)
  const { usuario, tem } = useAuth()
  const acao = useAcao()
  const p = useApi(`p${id}`, () => projetosService.obter(id))
  const mons = useApi(`m${id}`, () => projetosService.monitoramentos(id))
  const creds = useApi(`c${id}`, () => creditosService.listar({ id_projeto: id }))
  const evid = useApi(`e${id}`, () => projetosService.evidencias(id))
  const hist = useApi(`h${id}`, () => projetosService.historico(id))
  const [modal, setModal] = useState<'mon' | 'reg' | 'evid' | 'resp' | null>(null)
  const [candidatos, setCandidatos] = useState<UsuarioResumo[]>([])
  const [monAtual, setMonAtual] = useState<Monitoramento | null>(null)
  const [f, setF] = useState<Record<string, string>>({})
  const campo = (k: string) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })

  if (p.carregando) return <Carregando />
  if (p.erro || !p.dados) return <Alert>{p.erro ?? 'Projeto não encontrado'}</Alert>
  const proj = p.dados
  const dono = tem('VENDEDOR') && usuario?.id_empresa === proj.id_empresa
  const gestor = dono || tem('ADMINISTRADOR')
  const recarregar = () => { p.recarregar(); mons.recarregar(); creds.recarregar(); evid.recarregar(); hist.recarregar() }
  const abrirResponsavel = async () => {
    const lista = await acao.executar(() => projetosService.responsaveis(id))
    if (lista) {
      const atual = lista.find((u) => u.id_usuario === proj.responsavel.id_usuario) ?? lista[0]
      setCandidatos(lista); setF({ resp: atual ? String(atual.id_usuario) : '' }); setModal('resp')
    }
  }
  const rodar = async (fn: () => Promise<unknown>) => { if (await acao.executar(fn)) { setModal(null); setF({}); recarregar() } }

  async function salvar(e: FormEvent) {
    e.preventDefault()
    if (modal === 'mon') await rodar(() => projetosService.criarMonitoramento(id, { periodo_inicio: f.inicio, periodo_fim: f.fim, descricao: f.descricao }))
    if (modal === 'reg' && monAtual) await rodar(() => projetosService.adicionarRegistro(monAtual.id_monitoramento,
      { tipo: f.tipo ?? 'REMOCAO', quantidade_tco2e: f.qtd, data_registro: f.data ?? hoje(), descricao: f.descricao }))
    if (modal === 'resp') await rodar(() => projetosService.atualizar(id, { id_usuario_responsavel: Number(f.resp) }))
    if (modal === 'evid') await rodar(() => projetosService.adicionarEvidencia(id,
      { titulo: f.titulo, tipo: f.tipo ?? 'RELATORIO', caminho_arquivo: f.caminho, descricao: f.descricao }))
  }

  return (
    <>
      <PageHeader titulo={proj.nome} etiqueta={<StatusBadge valor={proj.status} />} voltar={{ to: '/projetos', label: 'Projetos' }}
        acoes={dono && (
          <>
            {['EM_ANALISE', 'REJEITADO'].includes(proj.status) && <ButtonLink variant="secondary" to={`/projetos/${id}/editar`}>Editar</ButtonLink>}
            {['EM_ANALISE', 'REJEITADO'].includes(proj.status) && <Button disabled={acao.enviando} onClick={() => rodar(() => projetosService.enviar(id))}>Enviar para certificação</Button>}
          </>
        )} />
      {acao.erro && !modal && <div className="mb-4"><Alert>{acao.erro}</Alert></div>}
      {tem('ADMINISTRADOR') && (
        <div className="mb-4 flex gap-2">
          {proj.status === 'APROVADO' && <Button variant="danger" onClick={() => rodar(() => projetosService.situacao(id, 'SUSPENSO'))}>Suspender projeto</Button>}
          {proj.status === 'SUSPENSO' && <Button onClick={() => rodar(() => projetosService.situacao(id, 'APROVADO'))}>Reativar projeto</Button>}
        </div>
      )}
      <Card title="Dados do projeto" className="mb-6">
        <Dados colunas={3} itens={[
          { rotulo: 'Empresa', valor: proj.empresa.razao_social },
          { rotulo: 'Tipo', valor: tipoProjeto(proj.tipo) },
          { rotulo: 'Localização', valor: proj.localizacao ?? '—' },
          { rotulo: 'Área', valor: proj.area_hectares ? `${numero(proj.area_hectares)} ha` : '—' },
          { rotulo: 'Certificadora', valor: proj.certificadora?.nome ?? 'Não definida' },
          { rotulo: 'Responsável', valor: (
            <span className="flex items-center gap-2">{proj.responsavel.nome}
              {gestor && <button type="button" className="text-xs text-brand-700 hover:underline" onClick={abrirResponsavel}>Trocar</button>}
            </span>
          ) },
          { rotulo: 'Período', valor: `${data(proj.data_inicio)} a ${data(proj.data_termino_prevista)}` },
          { rotulo: 'Metodologias', valor: proj.metodologias.map((m) => `${m.nome} v${m.versao}`).join(', ') || '—' },
          { rotulo: 'Cadastrado em', valor: dataHora(proj.criado_em) },
        ]} />
        {proj.descricao && <p className="mt-4 text-sm text-slate-600">{proj.descricao}</p>}
      </Card>

      <Card title="Monitoramentos" subtitle="Registros de emissão, redução e remoção. O saldo líquido aprovado pela certificadora vira um novo lote de crédito." className="mb-6"
        actions={dono && proj.status === 'APROVADO' && <Button variant="secondary" onClick={() => setModal('mon')}>Novo monitoramento</Button>}>
        {mons.carregando ? <Carregando /> : !mons.dados?.length ? <Vazio>Nenhum monitoramento.</Vazio> : (
          <Tabela colunas={['Período', 'Registros', 'Saldo líquido', 'Status', '']}>
            {mons.dados.map((m) => (
              <tr key={m.id_monitoramento}>
                <td className="td pl-5">{data(m.periodo_inicio)} a {data(m.periodo_fim)}</td>
                <td className="td text-xs">{m.registros.map((r) => `${status(r.tipo)}: ${numero(r.quantidade_tco2e)}`).join(' · ') || '—'}</td>
                <td className="td font-semibold">{toneladas(m.saldo_liquido_tco2e)}</td>
                <td className="td"><StatusBadge valor={m.status} />{m.detalhamento_status && <p className="mt-1 text-xs text-slate-500">{m.detalhamento_status}</p>}</td>
                <td className="td pr-5 whitespace-nowrap">
                  {dono && m.status === 'EM_ANDAMENTO' && (
                    <span className="flex gap-2">
                      <Button variant="ghost" onClick={() => { setMonAtual(m); setModal('reg') }}>Registrar</Button>
                      <Button variant="ghost" disabled={!m.registros.length} onClick={() => rodar(() => projetosService.concluirMonitoramento(m.id_monitoramento))}>Concluir</Button>
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Créditos emitidos">
          {!creds.dados?.length ? <Vazio>Nenhum crédito emitido.</Vazio> : (
            <ul className="divide-y divide-slate-100">
              {creds.dados.map((c) => (
                <li key={c.id_credito} className="flex items-center justify-between gap-3 py-2 text-sm">
                  <Link to={`/creditos/${c.id_credito}`} className="font-mono text-xs text-brand-700 hover:underline">{c.codigo_rastreabilidade}</Link>
                  <span>{toneladas(c.quantidade_tco2e)}</span>
                  <StatusBadge valor={c.status} />
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card title="Evidências" actions={dono && <Button variant="secondary" onClick={() => setModal('evid')}>Adicionar</Button>}>
          {!evid.dados?.length ? <Vazio>Nenhuma evidência enviada.</Vazio> : (
            <ul className="divide-y divide-slate-100">
              {evid.dados.map((e) => (
                <li key={e.id_evidencia} className="py-2 text-sm">
                  <a href={e.caminho_arquivo} target="_blank" rel="noreferrer noopener" className="font-medium text-brand-700 hover:underline">{e.titulo}</a>
                  <span className="ml-2 text-xs text-slate-500">{e.tipo} · {dataHora(e.data_envio)}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <Card title="Histórico" className="mt-6">
        {hist.carregando ? <Carregando /> : !hist.dados?.length ? <Vazio>Nenhum evento registrado.</Vazio> : (
          <ol className="space-y-2 border-l border-slate-200 pl-4">
            {hist.dados.map((ev) => (
              <li key={ev.id_log} className="text-sm">
                <span className="font-medium text-slate-800">{EVENTOS[ev.acao] ?? ev.acao}</span>
                <span className="ml-2 text-xs text-slate-500">{dataHora(ev.data_hora)}{ev.usuario && ` · ${ev.usuario.nome} (${PERFIS[ev.usuario.perfil]})`}</span>
              </li>
            ))}
          </ol>
        )}
      </Card>

      <Modal aberto={modal !== null} onFechar={() => { setModal(null); acao.setErro(null) }}
        titulo={modal === 'mon' ? 'Novo monitoramento' : modal === 'reg' ? 'Registrar medição' : modal === 'resp' ? 'Trocar responsável' : 'Adicionar evidência'}>
        <form onSubmit={salvar} className="space-y-4">
          {acao.erro && <Alert>{acao.erro}</Alert>}
          {modal === 'mon' && (
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Início"><input className="input" type="date" required onChange={campo('inicio')} /></Field>
              <Field label="Fim"><input className="input" type="date" required onChange={campo('fim')} /></Field>
            </div>
          )}
          {modal === 'reg' && (
            <div className="grid gap-4 sm:grid-cols-3">
              <Field label="Tipo">
                <select className="input" value={f.tipo ?? 'REMOCAO'} onChange={campo('tipo')}>
                  <option value="REMOCAO">Remoção</option><option value="REDUCAO">Redução</option><option value="EMISSAO">Emissão</option>
                </select>
              </Field>
              <Field label="Quantidade (tCO₂e)"><input className="input" type="number" step="0.0001" min="0.0001" required onChange={campo('qtd')} /></Field>
              <Field label="Data"><input className="input" type="date" required value={f.data ?? hoje()} onChange={campo('data')} /></Field>
            </div>
          )}
          {modal === 'evid' && (
            <>
              <Field label="Título"><input className="input" required minLength={3} onChange={campo('titulo')} /></Field>
              <Field label="Tipo"><input className="input" required placeholder="RELATORIO, FOTO, LAUDO…" onChange={campo('tipo')} /></Field>
              <Field label="Link do arquivo" ajuda="Endereço https:// do documento"><input className="input" type="url" required onChange={campo('caminho')} /></Field>
            </>
          )}
          {modal === 'resp' && (
            <Field label="Responsável" ajuda="Somente vendedores ativos da empresa do projeto">
              <select className="input" value={f.resp ?? ''} onChange={campo('resp')}>
                {candidatos.map((u) => <option key={u.id_usuario} value={u.id_usuario}>{u.nome}</option>)}
              </select>
            </Field>
          )}
          {modal !== 'resp' && <Field label="Descrição"><textarea className="input" rows={2} onChange={campo('descricao')} /></Field>}
          <Button type="submit" disabled={acao.enviando}>Salvar</Button>
        </form>
      </Modal>
    </>
  )
}
