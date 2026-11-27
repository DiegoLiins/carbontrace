import { useMemo, useState } from 'react'
import { Alert, ButtonLink, Carregando, Icone, PageHeader, Vazio } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService } from '../services'
import { livre } from '../utils/compras'
import { moeda, tipoProjeto, toneladas } from '../utils/format'

type Ordem = 'recentes' | 'menor-preco' | 'maior-preco' | 'maior-volume'

/** Vitrine de compra: anúncios ativos de créditos validados, em cartões. */
export default function Comprar() {
  const { usuario, tem } = useAuth()
  const ofertas = useApi('ofertas-vitrine', () => creditosService.ofertas())
  const [busca, setBusca] = useState('')
  const [tipo, setTipo] = useState('')
  const [padrao, setPadrao] = useState('')
  const [ordem, setOrdem] = useState<Ordem>('recentes')

  const todas = useMemo(() => ofertas.dados ?? [], [ofertas.dados])
  const tipos = useMemo(() => [...new Set(todas.map((o) => o.credito.projeto.tipo).filter(Boolean))] as string[], [todas])
  const padroes = useMemo(() => [...new Set(todas.map((o) => o.credito.projeto.certificadora?.nome).filter(Boolean))] as string[], [todas])

  const lista = todas
    .filter((o) => (!tipo || o.credito.projeto.tipo === tipo) && (!padrao || o.credito.projeto.certificadora?.nome === padrao) &&
      `${o.credito.projeto.nome} ${o.credito.projeto.localizacao ?? ''} ${o.empresa.razao_social} ${o.credito.codigo_rastreabilidade}`.toLowerCase().includes(busca.toLowerCase()))
    .sort((a, b) => ordem === 'menor-preco' ? Number(a.preco_tco2e) - Number(b.preco_tco2e)
      : ordem === 'maior-preco' ? Number(b.preco_tco2e) - Number(a.preco_tco2e)
        : ordem === 'maior-volume' ? Number(livre(b)) - Number(livre(a)) : b.id_oferta - a.id_oferta)

  return (
    <>
      <PageHeader titulo="Marketplace" subtitulo="Créditos de carbono validados pelo Auditor e anunciados pelos vendedores. Escolha um projeto, informe a quantidade e envie o pedido; a compra é concluída quando o Auditor aprova."
        acoes={tem('COMPRADOR', 'VENDEDOR') && <ButtonLink to="/minhas-compras" variant="secondary"><Icone nome="setas" className="h-4 w-4" />Minhas compras</ButtonLink>} />

      <div className="mb-6 grid gap-3 rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-4">
        <input className="input" placeholder="Buscar projeto, local ou vendedor" value={busca} onChange={(e) => setBusca(e.target.value)} aria-label="Buscar" />
        <select className="input" value={tipo} onChange={(e) => setTipo(e.target.value)} aria-label="Tipo de projeto">
          <option value="">Todos os tipos</option>
          {tipos.map((t) => <option key={t} value={t}>{tipoProjeto(t)}</option>)}
        </select>
        <select className="input" value={padrao} onChange={(e) => setPadrao(e.target.value)} aria-label="Padrão de certificação">
          <option value="">Todos os padrões</option>
          {padroes.map((p) => <option key={p} value={p}>{p}</option>)}
        </select>
        <select className="input" value={ordem} onChange={(e) => setOrdem(e.target.value as Ordem)} aria-label="Ordenar">
          <option value="recentes">Mais recentes</option>
          <option value="menor-preco">Menor preço</option>
          <option value="maior-preco">Maior preço</option>
          <option value="maior-volume">Maior quantidade disponível</option>
        </select>
      </div>

      {ofertas.erro && <Alert>{ofertas.erro}</Alert>}
      {ofertas.carregando ? <Carregando /> : !lista.length ? <Vazio icone="loja">Nenhum crédito à venda com esses filtros.</Vazio> : (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {lista.map((o) => {
            const disponivel = Number(livre(o))
            const proprio = o.id_empresa === usuario?.id_empresa
            return (
              <article key={o.id_oferta} className="flex flex-col overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm transition hover:shadow-md">
                <div className="bg-gradient-to-br from-brand-700 to-emerald-900 px-5 py-4 text-white">
                  <p className="text-xs font-medium uppercase tracking-wide text-brand-100">{tipoProjeto(o.credito.projeto.tipo)}</p>
                  <h2 className="mt-1 text-lg font-semibold leading-snug">{o.credito.projeto.nome}</h2>
                  {o.credito.projeto.localizacao && (
                    <p className="mt-1 flex items-center gap-1 text-xs text-brand-100"><Icone nome="mapa" className="h-3.5 w-3.5" />{o.credito.projeto.localizacao}</p>
                  )}
                </div>
                <div className="flex flex-1 flex-col gap-4 p-5">
                  <div className="flex flex-wrap gap-2 text-xs">
                    <span className="rounded-full bg-emerald-50 px-2.5 py-1 font-medium text-emerald-700">Validado pelo Auditor</span>
                    {o.credito.projeto.certificadora && <span className="rounded-full bg-sky-50 px-2.5 py-1 font-medium text-sky-700">{o.credito.projeto.certificadora.nome}</span>}
                  </div>
                  <dl className="grid grid-cols-2 gap-3 text-sm">
                    <div><dt className="label">Preço</dt><dd className="text-xl font-bold text-slate-900">{moeda(o.preco_tco2e)}<span className="text-xs font-normal text-slate-500"> /tCO₂e</span></dd></div>
                    <div><dt className="label">Disponível</dt><dd className="font-semibold text-slate-800">{toneladas(disponivel)}</dd></div>
                    <div className="col-span-2"><dt className="label">Vendedor</dt><dd className="text-slate-700">{o.empresa.razao_social}</dd></div>
                    <div className="col-span-2"><dt className="label">Código de rastreabilidade</dt><dd className="font-mono text-xs text-slate-600">{o.credito.codigo_rastreabilidade}</dd></div>
                  </dl>
                  <div className="mt-auto">
                    {!tem('COMPRADOR', 'VENDEDOR') ? null : proprio ? <p className="text-center text-xs text-slate-500">Anúncio da sua empresa</p>
                      : disponivel <= 0 ? <p className="text-center text-xs text-slate-500">Toda a quantidade já está em pedidos pendentes</p>
                        : <ButtonLink to={`/comprar/${o.id_oferta}`} className="w-full">Comprar</ButtonLink>}
                  </div>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </>
  )
}
