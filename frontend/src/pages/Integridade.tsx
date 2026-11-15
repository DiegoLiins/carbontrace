import { useState, type FormEvent } from 'react'
import { Alert, Button, Card, Carregando, Field, Hash, PageHeader, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { auditoriaService } from '../services'
import type { Verificacao, VerificacaoTransacao } from '../types'
import { dataHora } from '../utils/format'

export default function Integridade() {
  const [pagina, setPagina] = useState(1)
  const ledger = useApi(`l${pagina}`, () => auditoriaService.ledger(pagina, 20))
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
      <PageHeader titulo="Histórico de integridade" subtitulo="Cada transação concluída gera um elo no historico_ledger: SHA-256 do HASH anterior + dados canônicos da transação."
        acoes={<Button disabled={acao.enviando} onClick={async () => { const r = await acao.executar(auditoriaService.verificar); if (r) setCadeia(r) }}>Verificar cadeia inteira</Button>} />
      {acao.erro && <div className="mb-4"><Alert>{acao.erro}</Alert></div>}
      {cadeia && (
        <div className="mb-4">
          <Alert tipo={cadeia.integro ? 'sucesso' : 'erro'}>
            {cadeia.integro ? `Cadeia íntegra: ${cadeia.registros_integros}/${cadeia.total_registros} registros conferidos.` : `${cadeia.divergencias.length} divergência(s) encontradas:`}
            {!cadeia.integro && <ul className="mt-2 list-disc pl-5">{cadeia.divergencias.map((d, i) => <li key={i}>Transação #{d.id_transacao ?? '—'}: {d.motivo}</li>)}</ul>}
          </Alert>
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
