import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Field, Modal, PageHeader, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService, transacoesService } from '../services'
import type { Oferta } from '../types'
import { data, moeda, numero, tipoProjeto, toneladas } from '../utils/format'

export default function Mercado() {
  const { usuario, tem } = useAuth()
  const ofertas = useApi('ofertas', () => creditosService.ofertas())
  const acao = useAcao()
  const [busca, setBusca] = useState('')
  const [origem, setOrigem] = useState('')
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

  const livre = (o: Oferta) => o.quantidade_livre ?? o.quantidade_restante
  const lista = (ofertas.dados ?? []).filter((o) => (!origem || o.credito.origem_emissao === origem) &&
    `${o.credito.projeto.nome} ${o.empresa.razao_social} ${o.credito.codigo_rastreabilidade}`.toLowerCase().includes(busca.toLowerCase()))
  return (
    <>
      <PageHeader titulo="Marketplace" subtitulo="Anúncios ativos de créditos validados pelo Auditor. O preço é por tCO₂e; a compra fica pendente até a auditoria." />
      {ok && <div className="mb-4"><Alert tipo="sucesso">{ok}</Alert></div>}
      <Card>
        <div className="mb-4 flex flex-wrap gap-3">
          <input className="input max-w-xs" placeholder="Buscar projeto, empresa ou código" value={busca} onChange={(e) => setBusca(e.target.value)} />
          <select className="input max-w-xs" value={origem} onChange={(e) => setOrigem(e.target.value)} aria-label="Origem">
            <option value="">Todas as origens</option>
            <option value="APROVACAO_PROJETO">Aprovação do projeto</option>
            <option value="MONITORAMENTO">Monitoramento</option>
          </select>
        </div>
        {ofertas.erro && <Alert>{ofertas.erro}</Alert>}
        {ofertas.carregando ? <Carregando /> : !lista.length ? <Vazio icone="loja">Nenhum anúncio ativo.</Vazio> : (
          <Tabela colunas={['Crédito', 'Projeto de origem', 'Vendedor', 'Disponível', 'Preço por tCO₂e', '']}>
            {lista.map((o) => (
              <tr key={o.id_oferta}>
                <td className="td pl-5">
                  <Link to={`/creditos/${o.credito.id_credito}`} className="font-medium text-brand-700 hover:underline">{o.credito.codigo_rastreabilidade}</Link>
                  <p className="text-xs text-slate-500">
                    {o.credito.origem_emissao === 'MONITORAMENTO' ? `Monitoramento #${o.credito.id_monitoramento}` : 'Aprovação do projeto'} · emitido em {data(o.credito.data_emissao)}
                  </p>
                </td>
                <td className="td">
                  <Link to={`/projetos/${o.credito.id_projeto}`} className="text-brand-700 hover:underline">{o.credito.projeto.nome}</Link>
                  <p className="text-xs text-slate-500">{tipoProjeto(o.credito.projeto.tipo)}</p>
                </td>
                <td className="td">{o.empresa.razao_social}</td>
                <td className="td">
                  {toneladas(livre(o))}
                  {Number(o.quantidade_em_pedidos) > 0 && <p className="text-xs text-slate-500">{toneladas(o.quantidade_em_pedidos)} em pedidos pendentes</p>}
                </td>
                <td className="td font-semibold">{moeda(o.preco_tco2e)}</td>
                <td className="td pr-5">
                  {tem('COMPRADOR', 'VENDEDOR') && o.id_empresa !== usuario?.id_empresa &&
                    <Button disabled={Number(livre(o)) <= 0} onClick={() => { setOferta(o); setQtd(''); acao.setErro(null) }}>Comprar</Button>}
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
            <p className="text-sm text-slate-600">{oferta.credito.projeto.nome} — {moeda(oferta.preco_tco2e)} por tCO₂e, até {toneladas(livre(oferta))}.</p>
            <Field label="Quantidade (tCO₂e)">
              <input className="input" type="number" step="0.0001" min="0.0001" max={livre(oferta)} required value={qtd} onChange={(e) => setQtd(e.target.value)} />
            </Field>
            <p className="text-sm">Valor estimado: <strong>{moeda(Number(qtd || 0) * Number(oferta.preco_tco2e))}</strong> ({numero(qtd || 0)} × {moeda(oferta.preco_tco2e)})</p>
            <Alert tipo="info">A compra fica PENDENTE e a quantidade passa a contar como pedida neste anúncio. O saldo só muda de dono quando o auditor aprovar.</Alert>
            <Button type="submit" disabled={acao.enviando}>Confirmar pedido</Button>
          </form>
        )}
      </Modal>
    </>
  )
}
