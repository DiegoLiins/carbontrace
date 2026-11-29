import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Dados, Field, PageHeader, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService, transacoesService } from '../services'
import { data, moeda, numero, tipoProjeto, toneladas } from '../utils/format'
import { livre, totalCompra } from '../utils/compras'

/** Finalização da compra: quantidade, valor total, resumo e confirmação. Cria o pedido PENDENTE. */
export default function FinalizarCompra() {
  const { id } = useParams()
  const navegar = useNavigate()
  const { usuario } = useAuth()
  const ofertas = useApi(`ofertas-${id}`, () => creditosService.ofertas())
  const acao = useAcao()
  const [qtd, setQtd] = useState('')
  const [aceite, setAceite] = useState(false)

  const oferta = ofertas.dados?.find((o) => o.id_oferta === Number(id))
  if (ofertas.carregando) return <Carregando />
  if (!oferta) {
    return (
      <>
        <PageHeader titulo="Finalizar compra" voltar={{ to: '/mercado', label: 'Voltar ao Marketplace' }} />
        {ofertas.erro ? <Alert>{ofertas.erro}</Alert> : <Card><Vazio icone="loja">Este anúncio não está mais disponível.</Vazio></Card>}
      </>
    )
  }

  const maximo = Number(livre(oferta))
  const quantidade = Number(qtd || 0)
  const total = totalCompra(qtd || 0, oferta.preco_tco2e)
  const p = oferta.credito.projeto

  async function confirmar(e: FormEvent) {
    e.preventDefault()
    if (!oferta) return
    const t = await acao.executar(() => transacoesService.comprar({ id_oferta: oferta.id_oferta, quantidade: qtd, preco_esperado: oferta.preco_tco2e }))
    if (t) navegar(`/minhas-compras/${t.id_transacao}?novo=1`)
  }

  return (
    <>
      <PageHeader titulo="Finalizar compra" subtitulo="Confira o resumo e confirme. O pedido vai para o Auditor; os créditos entram na sua carteira quando ele aprovar."
        voltar={{ to: '/mercado', label: 'Voltar ao Marketplace' }} />
      <div className="grid gap-6 lg:grid-cols-5">
        <Card title="Crédito escolhido" className="lg:col-span-3">
          <div className="space-y-5">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-brand-700">{tipoProjeto(p.tipo)}</p>
              <Link to={`/projetos/${p.id_projeto}`} className="text-lg font-semibold text-slate-900 hover:text-brand-700">{p.nome}</Link>
              {p.localizacao && <p className="text-sm text-slate-500">{p.localizacao}</p>}
            </div>
            <Dados itens={[
              { rotulo: 'Vendedor', valor: oferta.empresa.razao_social },
              { rotulo: 'Padrão de certificação', valor: p.certificadora?.nome ?? '—' },
              { rotulo: 'Código de rastreabilidade', valor: <Link to={`/creditos/${oferta.credito.id_credito}`} className="font-mono text-xs text-brand-700 hover:underline">{oferta.credito.codigo_rastreabilidade}</Link> },
              { rotulo: 'Emitido em', valor: data(oferta.credito.data_emissao) },
              { rotulo: 'Preço por tCO₂e', valor: <strong>{moeda(oferta.preco_tco2e)}</strong> },
              { rotulo: 'Disponível para compra', valor: toneladas(maximo) },
            ]} />
          </div>
        </Card>

        <Card title="Resumo do pedido" className="lg:col-span-2">
          <form onSubmit={confirmar} className="space-y-4">
            {acao.erro && <Alert>{acao.erro}</Alert>}
            <Field label="Quantidade (tCO₂e)">
              <input className="input" type="number" step="0.0001" min="0.0001" max={maximo} required value={qtd} onChange={(e) => setQtd(e.target.value)} autoFocus />
            </Field>
            <div className="flex flex-wrap gap-2">
              {[1, 10, 50].filter((v) => v <= maximo).map((v) => (
                <button key={v} type="button" onClick={() => setQtd(String(v))} className="rounded-full border border-slate-300 px-3 py-1 text-xs text-slate-600 hover:border-brand-500 hover:text-brand-700">{v} t</button>
              ))}
              <button type="button" onClick={() => setQtd(String(maximo))} className="rounded-full border border-slate-300 px-3 py-1 text-xs text-slate-600 hover:border-brand-500 hover:text-brand-700">Tudo ({numero(maximo)} t)</button>
            </div>
            <dl className="space-y-2 rounded-xl bg-slate-50 p-4 text-sm">
              <div className="flex justify-between"><dt className="text-slate-500">Quantidade</dt><dd>{toneladas(quantidade)}</dd></div>
              <div className="flex justify-between"><dt className="text-slate-500">Preço unitário</dt><dd>{moeda(oferta.preco_tco2e)}</dd></div>
              <div className="flex justify-between border-t border-slate-200 pt-2 text-base"><dt className="font-semibold">Total</dt><dd className="font-bold text-brand-700">{moeda(total)}</dd></div>
              <div className="flex justify-between text-xs text-slate-500"><dt>Comprador</dt><dd>{usuario?.empresa?.razao_social ?? '—'}</dd></div>
            </dl>
            <label className="flex items-start gap-2 text-xs text-slate-600">
              <input type="checkbox" className="mt-0.5" checked={aceite} onChange={(e) => setAceite(e.target.checked)} required />
              Entendo que o pedido fica pendente até a aprovação do Auditor e que, depois de concluída, a compra não pode ser alterada.
            </label>
            <Button type="submit" className="w-full" disabled={acao.enviando || !aceite || quantidade <= 0 || quantidade > maximo}>
              {acao.enviando ? 'Enviando…' : 'Confirmar compra'}
            </Button>
          </form>
        </Card>
      </div>
    </>
  )
}
