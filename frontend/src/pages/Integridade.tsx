import { useState, type FormEvent } from 'react'
import { Alert, Button, Card, Carregando, Field, Hash, PageHeader, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { auditoriaService } from '../services'
import type { Verificacao, VerificacaoTransacao } from '../types'
import { dataHora } from '../utils/format'

function baixar(relatorio: Verificacao) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(relatorio, null, 2)], { type: 'application/json' }))
  const a = document.createElement('a')
  a.href = url
  a.download = `auditoria-hash-${relatorio.executado_em.slice(0, 19).replace(/[:T]/g, '-')}.json`
  a.click()
  URL.revokeObjectURL(url)
}

export default function Integridade() {
  const [pagina, setPagina] = useState(1)
  const ledger = useApi(`l${pagina}`, () => auditoriaService.ledger(pagina, 20))
  const historico = useApi('auditorias-ledger', auditoriaService.auditorias)
  const acao = useAcao()
  const [cadeia, setCadeia] = useState<Verificacao | null>(null)
  const [idT, setIdT] = useState('')
  const [unica, setUnica] = useState<VerificacaoTransacao | null>(null)

  async function verificarUma(e: FormEvent) {
    e.preventDefault()
    const r = await acao.executar(() => auditoriaService.verificarTransacao(Number(idT)))
    if (r) setUnica(r)
  }

  const total = ledger.dados ? Math.max(1, Math.ceil(ledger.dados.total / ledger.dados.tamanho)) : 1
  return (
    <>
      <PageHeader titulo="Histórico de integridade" subtitulo="Cada transação concluída gera um elo no historico_ledger: SHA-256 do HASH anterior + dados canônicos da transação. É uma cadeia de hashes para rastreabilidade e verificação, não uma blockchain distribuída."
        acoes={<Button disabled={acao.enviando} onClick={async () => { const r = await acao.executar(auditoriaService.verificar); if (r) { setCadeia(r); historico.recarregar() } }}>Verificar cadeia inteira</Button>} />
      {acao.erro && <div className="mb-4"><Alert>{acao.erro}</Alert></div>}
      {cadeia && (
        <div className="mb-4">
          <Alert tipo={cadeia.integro ? 'sucesso' : 'erro'}>
            {cadeia.integro
              ? `Cadeia íntegra: ${cadeia.registros_integros}/${cadeia.total_registros} registros conferidos e ${cadeia.transacoes_concluidas} transações concluídas registradas.`
              : `${cadeia.divergencias.length} inconsistência(s) encontradas. ${cadeia.registros_integros}/${cadeia.total_registros} registros íntegros${cadeia.primeira_quebra ? `; primeiro registro com problema: #${cadeia.primeira_quebra}` : ''}.`}
          </Alert>
          {!cadeia.integro && (
            <Card title="Inconsistências" className="mt-4">
              <Tabela colunas={['Código', 'Registro', 'Transação', 'Descrição', 'Esperado / encontrado']}>
                {cadeia.divergencias.map((d, i) => (
                  <tr key={i}>
                    <td className="td pl-5 font-mono text-xs">{d.codigo}</td>
                    <td className="td">{d.id_historico ? `#${d.id_historico}` : '—'}</td>
                    <td className="td">{d.id_transacao ? `#${d.id_transacao}` : '—'}</td>
                    <td className="td text-sm">{d.motivo}{d.campos.length > 0 && <p className="text-xs text-slate-500">Campos: {d.campos.join(', ')}</p>}</td>
                    <td className="td pr-5 font-mono text-xs break-all">{d.esperado || d.encontrado ? <>{d.esperado ?? '—'}<br />{d.encontrado ?? '—'}</> : '—'}</td>
                  </tr>
                ))}
              </Tabela>
            </Card>
          )}
          <p className="mt-2 text-xs text-slate-500">
            {cadeia.algoritmo} · executada em {dataHora(cadeia.executado_em)}{' '}
            <button type="button" className="text-brand-700 hover:underline" onClick={() => baixar(cadeia)}>Baixar relatório (JSON)</button>
          </p>
        </div>
      )}
      <Card title="Verificar uma transação" className="mb-6">
        <form onSubmit={verificarUma} className="flex flex-wrap items-end gap-3">
          <Field label="Nº da transação"><input className="input w-40" type="number" min="1" required value={idT} onChange={(e) => setIdT(e.target.value)} /></Field>
          <Button type="submit" variant="secondary">Verificar</Button>
        </form>
        {unica && (
          <div className="mt-4">
            <Alert tipo={unica.integro ? 'sucesso' : 'erro'}>
              {!unica.registrado ? 'Transação sem registro no ledger (só transações concluídas são registradas).' : unica.integro ? 'HASH confere com os dados atuais.' : unica.motivos.join('; ')}
            </Alert>
            {unica.hash_atual && <p className="mt-2 text-sm">HASH: <Hash valor={unica.hash_atual} completo /></p>}
          </div>
        )}
      </Card>
      <Card title="Auditorias executadas" className="mb-6">
        {historico.carregando ? <Carregando /> : !historico.dados?.length ? <Vazio icone="cadeia">Nenhuma auditoria executada ainda.</Vazio> : (
          <Tabela colunas={['Data', 'Executada por', 'Resultado', 'Registros', 'Envolvidos']}>
            {historico.dados.map((a) => (
              <tr key={a.id_log}>
                <td className="td pl-5 text-xs">{dataHora(a.data_hora)}</td>
                <td className="td">{a.usuario?.nome ?? 'Rotina do sistema'}</td>
                <td className="td">{a.detalhes?.integro ? <span className="text-brand-700">Íntegra</span> : <span className="text-red-700">{a.detalhes?.divergencias ?? '?'} inconsistência(s)</span>}</td>
                <td className="td">{a.detalhes ? `${a.detalhes.registros_integros}/${a.detalhes.total_registros}` : '—'}</td>
                <td className="td pr-5 text-xs">{a.detalhes?.registros_envolvidos?.length ? a.detalhes.registros_envolvidos.map((n) => `#${n}`).join(', ') : '—'}</td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
      <Card title="Elos do ledger">
        {ledger.carregando ? <Carregando /> : !ledger.dados?.itens.length ? <Vazio icone="cadeia">Nenhuma transação concluída ainda.</Vazio> : (
          <>
            <Tabela colunas={['Elo', 'Transação', 'HASH anterior', 'HASH atual', 'Registrado em']}>
              {ledger.dados.itens.map((e) => (
                <tr key={e.id_historico}>
                  <td className="td pl-5 font-mono text-xs">#{e.id_historico}</td>
                  <td className="td">#{e.id_transacao}</td>
                  <td className="td">{e.hash_anterior ? <Hash valor={e.hash_anterior} /> : <span className="text-xs text-slate-400">início da cadeia</span>}</td>
                  <td className="td"><Hash valor={e.hash_atual} /></td>
                  <td className="td pr-5 text-xs">{dataHora(e.registrado_em)}</td>
                </tr>
              ))}
            </Tabela>
            <div className="mt-4 flex items-center gap-3 text-sm">
              <Button variant="secondary" disabled={pagina <= 1} onClick={() => setPagina(pagina - 1)}>Anterior</Button>
              <span>Página {pagina} de {total}</span>
              <Button variant="secondary" disabled={pagina >= total} onClick={() => setPagina(pagina + 1)}>Próxima</Button>
            </div>
          </>
        )}
      </Card>
    </>
  )
}
