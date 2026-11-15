import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Field, Modal, PageHeader, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService, transacoesService } from '../services'
import type { Oferta } from '../types'
import { moeda, numero, tipoProjeto, toneladas } from '../utils/format'

export default function Mercado() {
  const { usuario, tem } = useAuth()
  const ofertas = useApi('ofertas', () => creditosService.ofertas())
  const acao = useAcao()
  const [busca, setBusca] = useState('')
  const [oferta, setOferta] = useState<Oferta | null>(null)
  const [qtd, setQtd] = useState('')
  const [ok, setOk] = useState<string | null>(null)

  async function comprar(e: FormEvent) {
    e.preventDefault()
    if (!oferta) return
    const t = await acao.executar(() => transacoesService.comprar({ id_oferta: oferta.id_oferta, quantidade: qtd, preco_esperado: oferta.preco_tco2e }))
    if (t) {
      setOferta(null)
      setOk(`Pedido #${t.id_transacao} criado como PENDENTE. O saldo só é transferido depois da aprovação do auditor.`)
      ofertas.recarregar()
    }
  }

  const lista = (ofertas.dados ?? []).filter((o) => `${o.credito.projeto.nome} ${o.empresa.razao_social}`.toLowerCase().includes(busca.toLowerCase()))
  return (
    <>
      <PageHeader titulo="Marketplace" subtitulo="Anúncios ativos de créditos. O preço é por tCO₂e; a compra fica pendente até a auditoria." />
      {ok && <div className="mb-4"><Alert tipo="sucesso">{ok}</Alert></div>}
      <Card>
        <input className="input mb-4 max-w-xs" placeholder="Buscar projeto ou empresa" value={busca} onChange={(e) => setBusca(e.target.value)} />
        {ofertas.erro && <Alert>{ofertas.erro}</Alert>}
        {ofertas.carregando ? <Carregando /> : !lista.length ? <Vazio icone="loja">Nenhum anúncio ativo.</Vazio> : (
          <Tabela colunas={['Projeto', 'Vendedor', 'Disponível', 'Preço por tCO₂e', '']}>
            {lista.map((o) => (
              <tr key={o.id_oferta}>
                <td className="td pl-5">
                  <Link to={`/creditos/${o.credito.id_credito}`} className="font-medium text-brand-700 hover:underline">{o.credito.projeto.nome}</Link>
                  <p className="text-xs text-slate-500">{tipoProjeto(o.credito.projeto.tipo)} · {o.credito.codigo_rastreabilidade}</p>
                </td>
                <td className="td">{o.empresa.razao_social}</td>
                <td className="td">{toneladas(o.quantidade_restante)}</td>
                <td className="td font-semibold">{moeda(o.preco_tco2e)}</td>
                <td className="td pr-5">
                  {tem('COMPRADOR', 'VENDEDOR') && o.id_empresa !== usuario?.id_empresa &&
                    <Button onClick={() => { setOferta(o); setQtd(''); acao.setErro(null) }}>Comprar</Button>}
                </td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
      <Modal aberto={!!oferta} onFechar={() => setOferta(null)} titulo="Solicitar compra">
        {oferta && (
          <form onSubmit={comprar} className="space-y-4">
            {acao.erro && <Alert>{acao.erro}</Alert>}
            <p className="text-sm text-slate-600">{oferta.credito.projeto.nome} — {moeda(oferta.preco_tco2e)} por tCO₂e, até {toneladas(oferta.quantidade_restante)}.</p>
            <Field label="Quantidade (tCO₂e)">
              <input className="input" type="number" step="0.0001" min="0.0001" max={oferta.quantidade_restante} required value={qtd} onChange={(e) => setQtd(e.target.value)} />
            </Field>
            <p className="text-sm">Valor estimado: <strong>{moeda(Number(qtd || 0) * Number(oferta.preco_tco2e))}</strong> ({numero(qtd || 0)} × {moeda(oferta.preco_tco2e)})</p>
            <Alert tipo="info">A compra fica PENDENTE. Nada é reservado: o saldo é conferido e transferido só quando o auditor aprovar.</Alert>
            <Button type="submit" disabled={acao.enviando}>Confirmar pedido</Button>
          </form>
        )}
      </Modal>
    </>
  )
}
