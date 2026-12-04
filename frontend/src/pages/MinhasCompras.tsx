import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Abas, Alert, Button, ButtonLink, Card, Carregando, Icone, PageHeader, Stat, StatusBadge, Vazio } from '../components/ui'
import { EtapasCompra } from '../components/compras'
import { resumoCompras } from '../utils/compras'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useIntervalo } from '../hooks/useIntervalo'
import { useAuth } from '../hooks/useAuth'
import { transacoesService } from '../services'
import { dataHora, inteiro, moeda, toneladas } from '../utils/format'

type Aba = '' | 'PENDENTE' | 'CONCLUIDA' | 'CANCELADA'
type Papel = 'compras' | 'vendas'

/** Compras (e, para o Vendedor, vendas) da empresa do usuário, com andamento, cancelamento do pedido pendente e comprovante. */
export default function MinhasCompras() {
  const { usuario, tem } = useAuth()
  const vendedor = tem('VENDEDOR')
  const [papel, setPapel] = useState<Papel>('compras')
  const compras = useApi(`minhas-${papel}`, () => transacoesService.listar(undefined, papel))
  const acao = useAcao()
  const [aba, setAba] = useState<Aba>('')
  const vendas = papel === 'vendas'

  const todas = compras.dados ?? []
  const r = resumoCompras(todas.filter((t) => t.tipo === 'COMPRA_VENDA'))
  const lista = todas.filter((t) => !aba || t.status === aba)
  useIntervalo(compras.atualizar, todas.some((t) => t.status === 'PENDENTE') ? 5000 : null)
  const contar = (s: Aba) => todas.filter((t) => !s || t.status === s).length

  return (
    <>
      <PageHeader titulo={vendedor ? 'Compras e vendas' : 'Minhas compras'}
        subtitulo="Acompanhe cada pedido: enviado, em auditoria e concluído. Pedidos concluídos têm comprovante com o HASH do ledger."
        acoes={<ButtonLink to="/mercado"><Icone nome="loja" className="h-4 w-4" />Comprar créditos</ButtonLink>} />
      {vendedor && (
        <div className="mb-6 inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-sm">
          {(['compras', 'vendas'] as const).map((p) => (
            <button key={p} type="button" onClick={() => { setPapel(p); setAba('') }}
              className={`rounded-lg px-5 py-2 text-sm font-semibold ${papel === p ? 'bg-brand-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}>
              {p === 'compras' ? 'Compras' : 'Vendas'}
            </button>
          ))}
        </div>
      )}
      <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label={vendas ? 'Vendas concluídas' : 'Compras concluídas'} valor={inteiro(r.concluidas)} icone="check" />
        <Stat label={vendas ? 'tCO₂e vendidas' : 'tCO₂e compensadas'} valor={toneladas(r.tco2e)} detalhe={vendas ? 'Soma das vendas concluídas' : 'Soma das compras concluídas'} icone="folha" tom="azul" />
        <Stat label={vendas ? 'Valor recebido' : 'Valor investido'} valor={moeda(r.valor)} icone="moeda" tom="violeta" />
        <Stat label="Em auditoria" valor={inteiro(r.pendentes)} detalhe="Pedidos aguardando o Auditor" icone="relogio" tom="ambar" />
      </div>
      <Abas ativa={aba} onTrocar={setAba} abas={[
        { id: '', rotulo: 'Todas', contador: contar('') }, { id: 'PENDENTE', rotulo: 'Em auditoria', contador: contar('PENDENTE') },
        { id: 'CONCLUIDA', rotulo: 'Concluídas', contador: contar('CONCLUIDA') }, { id: 'CANCELADA', rotulo: 'Canceladas', contador: contar('CANCELADA') },
      ]} />
      {(compras.erro || acao.erro) && <div className="mb-4"><Alert>{compras.erro ?? acao.erro}</Alert></div>}
      {compras.carregando ? <Carregando /> : !lista.length ? (
        <Card>{vendas ? <Vazio icone="loja">Nenhuma venda aqui ainda.</Vazio>
          : <Vazio icone="loja" acao={<ButtonLink to="/mercado">Ver créditos à venda</ButtonLink>}>Nenhuma compra aqui ainda.</Vazio>}</Card>
      ) : (
        <div className="space-y-4">
          {lista.map((t) => {
            const item = t.itens[0]
            return (
              <Card key={t.id_transacao}>
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs text-slate-500">Pedido #{t.id_transacao}</span>
                      <StatusBadge valor={t.status} />
                      {t.tipo === 'TRANSFERENCIA' && <span className="rounded-full bg-sky-50 px-2 py-0.5 text-xs font-semibold text-sky-700">Transferência</span>}
                    </div>
                    <Link to={`/minhas-compras/${t.id_transacao}`} className="mt-1 block text-base font-semibold text-slate-900 hover:text-brand-700">
                      {item?.credito.projeto.nome ?? `Crédito ${item?.credito.codigo_rastreabilidade}`}
                    </Link>
                    <p className="text-xs text-slate-500">
                      {vendas ? `Comprador: ${t.empresa_destino.razao_social}` : `Vendedor: ${t.empresa_origem.razao_social}`}
                      {vendas ? ` · Pedido por ${t.solicitante.nome}` : ''} · {dataHora(t.data_transacao)}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-lg font-bold text-slate-900">{moeda(t.valor_total)}</p>
                    <p className="text-sm text-slate-500">{toneladas(t.quantidade_total)}</p>
                  </div>
                </div>
                <div className="mt-4 flex flex-wrap items-center justify-between gap-4 border-t border-slate-100 pt-4">
                  <EtapasCompra transacao={t} />
                  <div className="flex gap-2">
                    {t.status === 'PENDENTE' && t.solicitante.id_usuario === usuario?.id_usuario && (
                      <Button variant="secondary" disabled={acao.enviando}
                        onClick={async () => { if (window.confirm(`Cancelar o pedido #${t.id_transacao}?`) && await acao.executar(() => transacoesService.cancelar(t.id_transacao))) compras.recarregar() }}>
                        Cancelar pedido
                      </Button>
                    )}
                    <ButtonLink to={`/minhas-compras/${t.id_transacao}`} variant={t.status === 'CONCLUIDA' ? 'primary' : 'secondary'}>
                      <Icone nome="documento" className="h-4 w-4" />{t.status === 'CONCLUIDA' ? 'Comprovante' : 'Detalhes'}
                    </ButtonLink>
                  </div>
                </div>
              </Card>
            )
          })}
        </div>
      )}
    </>
  )
}
