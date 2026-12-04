import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Field, Modal, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { TabelaTransacoes } from '../components/TabelaTransacoes'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useIntervalo } from '../hooks/useIntervalo'
import { useAuth } from '../hooks/useAuth'
import { projetosService, transacoesService, validacaoService } from '../services'
import type { Credito, Transacao } from '../types'
import { data, dataHora, moeda, status, tipoProjeto, toneladas } from '../utils/format'

type Alvo =
  | { tipo: 'transacao'; t: Transacao; aprovar: boolean }
  | { tipo: 'credito'; c: Credito; aprovar: boolean }

export default function Auditoria() {
  const { tem } = useAuth()
  const auditor = tem('AUDITOR')
  const pendentes = useApi('pendentes', () => transacoesService.listar('PENDENTE'))
  const creditos = useApi('validacoes-pendentes', validacaoService.pendentes)
  const projetos = useApi('projetos-aguardando', () => projetosService.listar({ status: 'AGUARDANDO_CERTIFICACAO' }))
  const historico = useApi('validacoes', () => validacaoService.historico())
  useIntervalo(() => { pendentes.atualizar(); creditos.atualizar() }, 5000)
  const acao = useAcao()
  const [alvo, setAlvo] = useState<Alvo | null>(null)
  const [texto, setTexto] = useState('')
  const [ok, setOk] = useState<string | null>(null)

  const abrir = (a: Alvo) => { setAlvo(a); setTexto(''); acao.setErro(null) }

  async function decidir(e: FormEvent) {
    e.preventDefault()
    if (!alvo) return
    if (alvo.tipo === 'credito') {
      const c = await acao.executar(() => validacaoService.decidir(alvo.c.id_credito, { aprovado: alvo.aprovar, justificativa: texto }))
      if (c) {
        setOk(alvo.aprovar ? `Crédito ${c.codigo_rastreabilidade} aprovado: o saldo foi liberado para comercialização.` : `Crédito ${c.codigo_rastreabilidade} reprovado e cancelado.`)
        setAlvo(null); creditos.recarregar(); historico.recarregar()
      }
      return
    }
    const t = await acao.executar(() => transacoesService.auditar(alvo.t.id_transacao, { resultado: alvo.aprovar ? 'APROVADA' : 'REPROVADA', parecer: texto }))
    if (t) {
      setOk(t.status === 'CONCLUIDA' ? `Transação #${t.id_transacao} aprovada e concluída: saldo transferido e registrada no ledger.` : `Transação #${t.id_transacao} reprovada e cancelada.`)
      setAlvo(null); pendentes.recarregar()
    }
  }

  const botoes = (aprovar: () => void, reprovar: () => void) => auditor && (
    <span className="flex gap-2 whitespace-nowrap">
      <Button onClick={aprovar}>Aprovar</Button>
      <Button variant="danger" onClick={reprovar}>Reprovar</Button>
    </span>
  )

  return (
    <>
      <PageHeader titulo="Auditoria" subtitulo="Validação de créditos emitidos e de transações. Toda decisão exige justificativa e fica registrada no log de auditoria, que não pode ser alterado nem apagado." />
      {ok && <div className="mb-4"><Alert tipo="sucesso">{ok}</Alert></div>}

      <Card title="Créditos aguardando validação" subtitle="O saldo fica bloqueado até a sua decisão. Confira o projeto, os monitoramentos e as evidências antes de decidir." className="mb-6">
        {creditos.erro && <Alert>{creditos.erro}</Alert>}
        {creditos.carregando ? <Carregando /> : !creditos.dados?.length ? <Vazio icone="escudo">Nenhum crédito aguardando validação.</Vazio> : (
          <Tabela colunas={['Código', 'Projeto', 'Empresa', 'Origem', 'Quantidade', 'Emissão', '']}>
            {creditos.dados.map((c) => (
              <tr key={c.id_credito}>
                <td className="td pl-5"><Link className="font-mono text-xs text-brand-700 hover:underline" to={`/creditos/${c.id_credito}`}>{c.codigo_rastreabilidade}</Link></td>
                <td className="td"><Link className="text-brand-700 hover:underline" to={`/projetos/${c.id_projeto}`}>{c.projeto.nome}</Link></td>
                <td className="td">{c.projeto.empresa.razao_social}</td>
                <td className="td">{status(c.origem_emissao)}{c.id_monitoramento ? ` #${c.id_monitoramento}` : ''}</td>
                <td className="td font-semibold">{toneladas(c.quantidade_tco2e)}</td>
                <td className="td">{data(c.data_emissao)}</td>
                <td className="td pr-5">{botoes(() => abrir({ tipo: 'credito', c, aprovar: true }), () => abrir({ tipo: 'credito', c, aprovar: false }))}</td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>

      <Card title="Transações aguardando auditoria" subtitle="Ao aprovar, o saldo é conferido e transferido na mesma operação; ao reprovar, a transação é cancelada." className="mb-6">
        {pendentes.erro && <Alert>{pendentes.erro}</Alert>}
        {pendentes.carregando ? <Carregando /> : !pendentes.dados?.length ? <Vazio icone="escudo">Nenhuma transação pendente.</Vazio> : (
          <TabelaTransacoes itens={pendentes.dados} acoes={(t) => botoes(() => abrir({ tipo: 'transacao', t, aprovar: true }), () => abrir({ tipo: 'transacao', t, aprovar: false }))} />
        )}
      </Card>

      <Card title="Projetos aguardando certificação" subtitle="Somente consulta: a decisão técnica sobre o projeto é da certificadora designada." className="mb-6">
        {projetos.carregando ? <Carregando /> : !projetos.dados?.length ? <Vazio>Nenhum projeto aguardando certificação.</Vazio> : (
          <Tabela colunas={['Projeto', 'Empresa', 'Tipo']}>
            {projetos.dados.map((p) => (
              <tr key={p.id_projeto}>
                <td className="td pl-5"><Link className="text-brand-700 hover:underline" to={`/projetos/${p.id_projeto}`}>{p.nome}</Link></td>
                <td className="td">{p.empresa.razao_social}</td>
                <td className="td pr-5">{tipoProjeto(p.tipo)}</td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>

      <Card title="Histórico de validações de créditos">
        {historico.erro && <Alert>{historico.erro}</Alert>}
        {historico.carregando ? <Carregando /> : !historico.dados?.length ? <Vazio>Nenhuma validação registrada.</Vazio> : (
          <Tabela colunas={['Data', 'Crédito', 'Decisão', 'Quantidade', 'Auditor', 'Justificativa']}>
            {historico.dados.map((v) => (
              <tr key={v.id_log}>
                <td className="td pl-5 text-xs whitespace-nowrap">{dataHora(v.data_hora)}</td>
                <td className="td"><Link className="font-mono text-xs text-brand-700 hover:underline" to={`/creditos/${v.id_registro_afetado}`}>{v.detalhes?.codigo_rastreabilidade ?? `#${v.id_registro_afetado}`}</Link></td>
                <td className="td"><StatusBadge valor={v.detalhes?.decisao ?? v.acao} /></td>
                <td className="td">{v.detalhes ? toneladas(v.detalhes.quantidade_tco2e) : '—'}</td>
                <td className="td">{v.usuario?.nome ?? '—'}</td>
                <td className="td pr-5 text-sm">{v.detalhes?.justificativa}</td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>

      <Modal aberto={!!alvo} onFechar={() => setAlvo(null)}
        titulo={alvo ? `${alvo.aprovar ? 'Aprovar' : 'Reprovar'} ${alvo.tipo === 'credito' ? 'crédito' : 'transação'}` : ''}>
        {alvo && (
          <form onSubmit={decidir} className="space-y-4">
            {acao.erro && <Alert>{acao.erro}</Alert>}
            {alvo.tipo === 'credito' ? (
              <p className="text-sm text-slate-600">{alvo.c.codigo_rastreabilidade}: {toneladas(alvo.c.quantidade_tco2e)} do projeto {alvo.c.projeto.nome}. {alvo.aprovar ? 'O saldo será liberado para anúncio e transferência.' : 'O crédito será cancelado e não poderá ser comercializado.'}</p>
            ) : (
              <p className="text-sm text-slate-600">#{alvo.t.id_transacao}: {alvo.t.empresa_origem.razao_social} → {alvo.t.empresa_destino.razao_social}, {toneladas(alvo.t.quantidade_total)}{alvo.t.valor_total ? ` por ${moeda(alvo.t.valor_total)}` : ''}.</p>
            )}
            <Field label={alvo.tipo === 'credito' ? 'Justificativa' : 'Parecer'}>
              <textarea className="input" rows={3} required minLength={alvo.tipo === 'credito' ? 10 : 3} maxLength={2000} value={texto} onChange={(e) => setTexto(e.target.value)} />
            </Field>
            <Button type="submit" variant={alvo.aprovar ? 'primary' : 'danger'} disabled={acao.enviando}>Confirmar</Button>
          </form>
        )}
      </Modal>
    </>
  )
}
