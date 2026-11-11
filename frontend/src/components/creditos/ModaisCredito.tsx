import { useState, type FormEvent } from 'react'
import { Alert, Button, Field, Modal } from '../ui'
import { useAuth } from '../../hooks/useAuth'
import { useApi } from '../../hooks/useApi'
import { creditosService } from '../../services/creditos'
import { projetosService } from '../../services/projetos'
import { transacoesService } from '../../services/transacoes'
import { moeda, toneladas, valorTotal } from '../../utils/format'
import type { Credito } from '../../types'

interface Props {
  onFechar: () => void
  onOk: (mensagem: string) => void
}

function useEnvio() {
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)
  async function executar(fn: () => Promise<unknown>, depois: () => void) {
    setErro(null)
    setEnviando(true)
    try {
      await fn()
      depois()
    } catch (e) {
      setErro((e as Error).message)
    } finally {
      setEnviando(false)
    }
  }
  return { erro, enviando, executar }
}

export function GerarCreditoModal({ onFechar, onOk, projetoId }: Props & { projetoId?: number }) {
  const { tem } = useAuth()
  const { dados: projetos } = useApi(projetoId ? null : 'projetos-ativos', () => projetosService.listar({ meus: !tem('ADMIN'), status: 'ATIVO' }))
  const [form, setForm] = useState({ projeto_id: projetoId ? String(projetoId) : '', ano_referencia: String(new Date().getFullYear()), toneladas_co2: '' })
  const { erro, enviando, executar } = useEnvio()

  function enviar(e: FormEvent) {
    e.preventDefault()
    executar(
      () => creditosService.gerar({ projeto_id: Number(form.projeto_id), ano_referencia: Number(form.ano_referencia), toneladas_co2: form.toneladas_co2 }),
      () => onOk('Geração de crédito registrada. Ela aguarda a validação de um auditor.'),
    )
  }

  return (
    <Modal titulo="Registrar geração de créditos" aberto onFechar={onFechar}>
      <form onSubmit={enviar} className="space-y-4">
        {erro && <Alert>{erro}</Alert>}
        {!projetoId && projetos?.length === 0 && <Alert tipo="info">Cadastre um projeto ativo antes de registrar créditos.</Alert>}
        {!projetoId && (
          <Field label="Projeto de origem">
            <select className="input" required value={form.projeto_id} onChange={(e) => setForm({ ...form, projeto_id: e.target.value })}>
              <option value="">Selecione…</option>
              {projetos?.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
            </select>
          </Field>
        )}
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Ano de referência"><input className="input" type="number" min={2000} max={2100} required value={form.ano_referencia} onChange={(e) => setForm({ ...form, ano_referencia: e.target.value })} /></Field>
          <Field label="Toneladas de CO₂e"><input className="input" type="number" step="0.01" min="0.01" required value={form.toneladas_co2} onChange={(e) => setForm({ ...form, toneladas_co2: e.target.value })} /></Field>
        </div>
        <p className="text-xs text-slate-500">O crédito nasce com status <strong>Pendente</strong> e só pode ser comercializado depois de aprovado por um auditor.</p>
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onFechar}>Cancelar</Button>
          <Button type="submit" disabled={enviando}>{enviando ? 'Registrando…' : 'Registrar'}</Button>
        </div>
      </form>
    </Modal>
  )
}

export function ValidarCreditoModal({ credito, onFechar, onOk }: Props & { credito: Credito }) {
  const [parecer, setParecer] = useState('')
  const { erro, enviando, executar } = useEnvio()
  const decidir = (resultado: 'APROVADO' | 'REJEITADO') =>
    executar(() => creditosService.validar(credito.id, resultado, parecer || null), () => onOk(resultado === 'APROVADO' ? 'Crédito aprovado.' : 'Crédito rejeitado.'))

  return (
    <Modal titulo="Validar crédito" aberto onFechar={onFechar}>
      <div className="space-y-4 text-sm">
        {erro && <Alert>{erro}</Alert>}
        <div className="rounded-xl bg-slate-50 p-4">
          <p className="font-mono text-xs text-slate-500">{credito.codigo_serial}</p>
          <p className="mt-1 font-semibold text-slate-800">{credito.projeto.nome}</p>
          <p className="text-slate-600">{toneladas(credito.toneladas_co2)} · ano {credito.ano_referencia}</p>
        </div>
        <Field label="Parecer técnico"><textarea className="input" rows={4} maxLength={1000} value={parecer} onChange={(e) => setParecer(e.target.value)} placeholder="Metodologia, evidências analisadas, ressalvas…" /></Field>
        <p className="text-xs text-slate-500">A validação é definitiva e fica registrada na cadeia de HASH.</p>
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="danger" disabled={enviando} onClick={() => decidir('REJEITADO')}>Rejeitar</Button>
          <Button disabled={enviando} onClick={() => decidir('APROVADO')}>Aprovar</Button>
        </div>
      </div>
    </Modal>
  )
}

export function OfertarCreditoModal({ credito, onFechar, onOk }: Props & { credito: Credito }) {
  const [preco, setPreco] = useState('')
  const { erro, enviando, executar } = useEnvio()

  function enviar(e: FormEvent) {
    e.preventDefault()
    executar(() => creditosService.ofertar(credito.id, preco), () => onOk('Crédito disponibilizado no marketplace.'))
  }

  return (
    <Modal titulo="Ofertar no marketplace" aberto onFechar={onFechar}>
      <form onSubmit={enviar} className="space-y-4 text-sm">
        {erro && <Alert>{erro}</Alert>}
        <p><span className="font-mono text-xs">{credito.codigo_serial}</span> · <strong>{toneladas(credito.toneladas_co2)}</strong></p>
        <Field label="Preço por tonelada (R$)"><input className="input" type="number" step="0.01" min="0.01" required value={preco} onChange={(e) => setPreco(e.target.value)} /></Field>
        {preco && <p className="text-slate-600">Valor total do lote: <strong>{moeda(valorTotal(preco, credito.toneladas_co2))}</strong></p>}
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onFechar}>Cancelar</Button>
          <Button type="submit" disabled={enviando}>Ofertar</Button>
        </div>
      </form>
    </Modal>
  )
}

export function ComprarCreditoModal({ credito, onFechar, onOk }: Props & { credito: Credito }) {
  const { erro, enviando, executar } = useEnvio()
  return (
    <Modal titulo="Confirmar compra" aberto onFechar={onFechar}>
      <div className="space-y-4 text-sm">
        {erro && <Alert>{erro}</Alert>}
        <div className="rounded-xl bg-slate-50 p-4">
          <p className="font-semibold text-slate-800">{credito.projeto.nome}</p>
          <p className="font-mono text-xs text-slate-500">{credito.codigo_serial}</p>
          <div className="mt-3 grid grid-cols-3 gap-2">
            <div><p className="label">Quantidade</p><p>{toneladas(credito.toneladas_co2)}</p></div>
            <div><p className="label">Preço/t</p><p>{moeda(credito.preco_tonelada)}</p></div>
            <div><p className="label">Total</p><p className="font-semibold text-brand-700">{moeda(valorTotal(credito.preco_tonelada, credito.toneladas_co2))}</p></div>
          </div>
        </div>
        <p className="text-xs text-slate-500">A compra é definitiva. O crédito não poderá ser vendido novamente, e a transação será registrada na cadeia de HASH. Se o vendedor alterar o preço antes da confirmação, a compra é recusada.</p>
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onFechar}>Cancelar</Button>
          <Button disabled={enviando} onClick={() => executar(() => transacoesService.comprar(credito.id, credito.preco_tonelada), () => onOk(`Compra concluída: ${credito.codigo_serial}.`))}>
            {enviando ? 'Processando…' : 'Confirmar compra'}
          </Button>
        </div>
      </div>
    </Modal>
  )
}
