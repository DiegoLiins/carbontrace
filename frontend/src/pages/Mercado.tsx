import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Hash, Icone, PageHeader, Stat, Vazio } from '../components/ui'
import { ComprarCreditoModal } from '../components/creditos/ModaisCredito'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService } from '../services/creditos'
import { moeda, TIPOS, toneladas, valorTotal } from '../utils/format'
import type { Credito, TipoProjeto } from '../types'

type Ordem = 'recentes' | 'menor_preco' | 'maior_volume'

export default function Mercado() {
  const { usuario, tem } = useAuth()
  const { dados, erro, carregando, recarregar } = useApi('mercado', () => creditosService.listar({ a_venda: true, status: 'VALIDADO' }))
  const [busca, setBusca] = useState('')
  const [tipo, setTipo] = useState<TipoProjeto | ''>('')
  const [ordem, setOrdem] = useState<Ordem>('recentes')
  const [selecionado, setSelecionado] = useState<Credito | null>(null)
  const [msg, setMsg] = useState<string | null>(null)

  const lista = useMemo(() => {
    const termo = busca.toLowerCase()
    const filtrada = (dados ?? []).filter((c) => (!tipo || c.projeto.tipo === tipo) && (!termo || c.projeto.nome.toLowerCase().includes(termo) || c.codigo_serial.toLowerCase().includes(termo)))
    if (ordem === 'menor_preco') return [...filtrada].sort((a, b) => Number(a.preco_tonelada) - Number(b.preco_tonelada))
    if (ordem === 'maior_volume') return [...filtrada].sort((a, b) => Number(b.toneladas_co2) - Number(a.toneladas_co2))
    return filtrada
  }, [dados, busca, tipo, ordem])

  const totalT = (dados ?? []).reduce((s, c) => s + Number(c.toneladas_co2), 0)
  const precoMedio = dados?.length ? (dados.reduce((s, c) => s + Number(c.preco_tonelada), 0) / dados.length) : 0

  return (
    <>
      <PageHeader titulo="Marketplace de créditos" subtitulo="Somente créditos validados por auditores e ofertados pelos proprietários aparecem aqui. Cada crédito só pode ser vendido uma vez." />
      {msg && <div className="mb-4"><Alert tipo="sucesso">{msg}</Alert></div>}
      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <Stat label="Ofertas disponíveis" valor={dados?.length ?? '—'} icone="loja" />
        <Stat label="Volume ofertado" valor={toneladas(totalT)} icone="globo" tom="azul" />
        <Stat label="Preço médio por tonelada" valor={moeda(precoMedio)} icone="moeda" tom="ambar" />
      </div>
      <Card className="mb-6">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative w-full sm:w-72">
            <Icone nome="busca" className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input className="input pl-9" placeholder="Projeto ou serial…" value={busca} onChange={(e) => setBusca(e.target.value)} />
          </div>
          <select className="input w-full sm:w-56" value={tipo} onChange={(e) => setTipo(e.target.value as TipoProjeto | '')} aria-label="Tipo de projeto">
            <option value="">Todos os tipos</option>
            {Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <select className="input w-full sm:w-48" value={ordem} onChange={(e) => setOrdem(e.target.value as Ordem)} aria-label="Ordenar">
            <option value="recentes">Mais recentes</option>
            <option value="menor_preco">Menor preço/t</option>
            <option value="maior_volume">Maior volume</option>
          </select>
        </div>
      </Card>
      {erro && <Alert>{erro}</Alert>}
      {carregando && !dados && <Carregando />}
      {dados && lista.length === 0 && <Card><Vazio icone="loja">Nenhuma oferta encontrada.</Vazio></Card>}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {lista.map((c) => (
          <article key={c.id} className="flex flex-col rounded-2xl border border-slate-200/80 bg-white shadow-sm transition hover:shadow-md">
            <div className="rounded-t-2xl bg-gradient-to-br from-brand-700 to-emerald-500 p-5 text-white">
              <p className="text-xs font-medium text-brand-100">{TIPOS[c.projeto.tipo]} · ano {c.ano_referencia}</p>
              <h3 className="mt-1 line-clamp-2 font-semibold">{c.projeto.nome}</h3>
              <p className="mt-3 text-3xl font-bold">{toneladas(c.toneladas_co2)}</p>
            </div>
            <div className="flex flex-1 flex-col p-5">
              <div className="flex items-end justify-between">
                <div>
                  <p className="label">Preço por tonelada</p>
                  <p className="font-semibold text-slate-800">{moeda(c.preco_tonelada)}</p>
                </div>
                <div className="text-right">
                  <p className="label">Total</p>
                  <p className="text-lg font-bold text-brand-700">{moeda(valorTotal(c.preco_tonelada, c.toneladas_co2))}</p>
                </div>
              </div>
              <div className="mt-4 space-y-1 text-xs text-slate-500">
                <p className="truncate">Vendedor: {c.proprietario.nome}</p>
                <p className="flex items-center gap-1">HASH <Hash valor={c.hash_registro} /></p>
              </div>
              <div className="mt-auto flex gap-2 pt-4">
                <Link to={`/creditos/${c.id}`} className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-center text-sm font-medium text-slate-700 hover:bg-slate-50">Detalhes</Link>
                {tem('COMPRADOR') && c.proprietario.id !== usuario?.id && <Button className="flex-1" onClick={() => setSelecionado(c)}>Comprar</Button>}
              </div>
            </div>
          </article>
        ))}
      </div>
      {selecionado && <ComprarCreditoModal credito={selecionado} onFechar={() => setSelecionado(null)} onOk={(m) => { setSelecionado(null); setMsg(m); recarregar() }} />}
    </>
  )
}
