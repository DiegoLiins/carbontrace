import { useState, type FormEvent } from 'react'
import { Alert, Button, Card, Carregando, Field, Modal, PageHeader, Vazio } from '../components/ui'
import { TabelaTransacoes } from '../components/TabelaTransacoes'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { transacoesService } from '../services'
import type { Transacao } from '../types'
import { moeda, toneladas } from '../utils/format'

export default function Auditoria() {
  const { tem } = useAuth()
  const pendentes = useApi('pendentes', () => transacoesService.listar('PENDENTE'))
  const acao = useAcao()
  const [alvo, setAlvo] = useState<{ t: Transacao; resultado: 'APROVADA' | 'REPROVADA' } | null>(null)
  const [parecer, setParecer] = useState('')
  const [ok, setOk] = useState<string | null>(null)

  async function decidir(e: FormEvent) {
    e.preventDefault()
    if (!alvo) return
    const t = await acao.executar(() => transacoesService.auditar(alvo.t.id_transacao, { resultado: alvo.resultado, parecer }))
    if (t) {
      setOk(t.status === 'CONCLUIDA' ? `Transação #${t.id_transacao} aprovada e concluída: saldo transferido e registrada no ledger.` : `Transação #${t.id_transacao} reprovada e cancelada.`)
      setAlvo(null)
      pendentes.recarregar()
    }
  }

  return (
    <>
      <PageHeader titulo="Auditoria de transações" subtitulo="Compras e transferências pendentes. Ao aprovar, o saldo é conferido e transferido na mesma operação; ao reprovar, a transação é cancelada." />
      {ok && <div className="mb-4"><Alert tipo="sucesso">{ok}</Alert></div>}
      <Card title="Aguardando auditoria">
        {pendentes.erro && <Alert>{pendentes.erro}</Alert>}
        {pendentes.carregando ? <Carregando /> : !pendentes.dados?.length ? <Vazio icone="escudo">Nenhuma transação pendente.</Vazio> : (
          <TabelaTransacoes itens={pendentes.dados} acoes={(t) => tem('AUDITOR') && (
            <span className="flex gap-2 whitespace-nowrap">
              <Button onClick={() => { setAlvo({ t, resultado: 'APROVADA' }); setParecer(''); acao.setErro(null) }}>Aprovar</Button>
              <Button variant="danger" onClick={() => { setAlvo({ t, resultado: 'REPROVADA' }); setParecer(''); acao.setErro(null) }}>Reprovar</Button>
            </span>
          )} />
        )}
      </Card>
      <Modal aberto={!!alvo} onFechar={() => setAlvo(null)} titulo={alvo?.resultado === 'APROVADA' ? 'Aprovar transação' : 'Reprovar transação'}>
        {alvo && (
          <form onSubmit={decidir} className="space-y-4">
            {acao.erro && <Alert>{acao.erro}</Alert>}
            <p className="text-sm text-slate-600">#{alvo.t.id_transacao}: {alvo.t.empresa_origem.razao_social} → {alvo.t.empresa_destino.razao_social}, {toneladas(alvo.t.quantidade_total)}{alvo.t.valor_total ? ` por ${moeda(alvo.t.valor_total)}` : ''}.</p>
            <Field label="Parecer"><textarea className="input" rows={3} required minLength={3} value={parecer} onChange={(e) => setParecer(e.target.value)} /></Field>
            <Button type="submit" variant={alvo.resultado === 'APROVADA' ? 'primary' : 'danger'} disabled={acao.enviando}>Confirmar</Button>
          </form>
        )}
      </Modal>
    </>
  )
}
