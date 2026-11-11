import { useState } from 'react'
import { Alert, Button, Card, Modal, PageHeader, Vazio } from '../components/ui'
import { api } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { hashCurto, moeda, TIPOS, toneladas } from '../utils/format'
import type { Credito } from '../types'
import { useApi } from '../hooks/useApi'

export default function Mercado() {
  const { usuario, tem } = useAuth()
  const { dados, erro, recarregar } = useApi<Credito[]>('/creditos?a_venda=true&status=VALIDADO')
  const [selecionado, setSelecionado] = useState<Credito | null>(null)
  const [msg, setMsg] = useState<{ tipo: 'sucesso' | 'erro'; texto: string } | null>(null)
  const [enviando, setEnviando] = useState(false)

  async function comprar() {
    if (!selecionado) return
    setEnviando(true)
    try {
      await api.post('/transacoes', { credito_id: selecionado.id, preco_tonelada: selecionado.preco_tonelada })
      setMsg({ tipo: 'sucesso', texto: `Compra concluída: ${selecionado.codigo_serial}.` })
    } catch (e) {
      setMsg({ tipo: 'erro', texto: (e as Error).message })
    } finally {
      setEnviando(false)
      setSelecionado(null)
      recarregar()
    }
  }

  return (
    <>
      <PageHeader titulo="Mercado de créditos" subtitulo="Créditos validados por auditores e disponíveis para compra" />
      {msg && <div className="mb-4"><Alert tipo={msg.tipo}>{msg.texto}</Alert></div>}
      {erro && <Alert>{erro}</Alert>}
      {dados?.length === 0 && <Card><Vazio>Nenhum crédito disponível no momento.</Vazio></Card>}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {dados?.map((c) => (
          <article key={c.id} className="flex flex-col rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <p className="text-xs font-medium text-brand-700">{TIPOS[c.projeto.tipo]}</p>
            <h3 className="mt-1 font-semibold text-slate-800">{c.projeto.nome}</h3>
            <p className="font-mono text-xs text-slate-400">{c.codigo_serial}</p>
            <div className="mt-4 flex items-end justify-between">
              <div>
                <p className="text-2xl font-bold text-slate-800">{toneladas(c.toneladas_co2)}</p>
                <p className="text-xs text-slate-500">ano {c.ano_referencia} · {moeda(c.preco_tonelada)}/t</p>
              </div>
              <p className="text-lg font-semibold text-brand-700">{moeda(Number(c.preco_tonelada) * Number(c.toneladas_co2))}</p>
            </div>
            <p className="mt-3 text-xs text-slate-400">Vendedor: {c.proprietario.nome} · HASH {hashCurto(c.hash_registro)}</p>
            {tem('COMPRADOR') && c.proprietario.id !== usuario?.id && (
              <Button className="mt-4" onClick={() => setSelecionado(c)}>Comprar</Button>
            )}
          </article>
        ))}
      </div>
      <Modal titulo="Confirmar compra" aberto={!!selecionado} onFechar={() => setSelecionado(null)}>
        {selecionado && (
          <div className="space-y-3 text-sm">
            <p>Você está comprando <strong>{toneladas(selecionado.toneladas_co2)}</strong> do projeto <strong>{selecionado.projeto.nome}</strong>.</p>
            <p>Valor total: <strong>{moeda(Number(selecionado.preco_tonelada) * Number(selecionado.toneladas_co2))}</strong></p>
            <p className="text-xs text-slate-500">A transação é definitiva: o crédito não poderá ser vendido novamente.</p>
            <div className="flex justify-end gap-2">
              <Button variant="secondary" onClick={() => setSelecionado(null)}>Cancelar</Button>
              <Button onClick={comprar} disabled={enviando}>{enviando ? 'Processando…' : 'Confirmar compra'}</Button>
            </div>
          </div>
        )}
      </Modal>
    </>
  )
}
