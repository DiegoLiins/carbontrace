import { Link, useParams, useSearchParams } from 'react-router-dom'
import { Alert, Button, ButtonLink, Card, Carregando, Dados, Hash, Icone, PageHeader, StatusBadge } from '../components/ui'
import { EtapasCompra } from '../components/compras'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useIntervalo } from '../hooks/useIntervalo'
import { auditoriaService, transacoesService } from '../services'
import type { VerificacaoTransacao } from '../types'
import { totalCompra } from '../utils/compras'
import { dataHora, moeda, tipoProjeto, toneladas } from '../utils/format'
import { useEffect, useRef, useState } from 'react'

/** Detalhe da compra e comprovante imprimível (com o HASH do ledger e a conferência de integridade). */
export default function Comprovante() {
  const { id } = useParams()
  const [params] = useSearchParams()
  const t = useApi(`compra-${id}`, () => transacoesService.obter(Number(id)))
  const concluida = t.dados?.status === 'CONCLUIDA'
  const registro = useApi(concluida ? `hash-${id}` : null, () => auditoriaService.verificarTransacao(Number(id)))
  const acao = useAcao()
  const [conferido, setConferido] = useState<VerificacaoTransacao | null>(null)
  const pendente = t.dados?.status === 'PENDENTE'
  useIntervalo(t.atualizar, pendente ? 4000 : null)
  const anterior = useRef<string | undefined>(undefined)
  const [decidido, setDecidido] = useState<'CONCLUIDA' | 'CANCELADA' | null>(null)
  useEffect(() => {
    const atual = t.dados?.status
    if (anterior.current === 'PENDENTE' && (atual === 'CONCLUIDA' || atual === 'CANCELADA')) setDecidido(atual)
    anterior.current = atual
  }, [t.dados?.status])

  if (t.erro) return <Alert>{t.erro}</Alert>
  if (!t.dados) return <Carregando />
  const c = t.dados
  const auditoria = c.auditorias[0]
  const hash = registro.dados?.hash_atual

  async function conferir() {
    const v = await acao.executar(() => auditoriaService.verificarTransacao(c.id_transacao))
    if (v) setConferido(v)
  }

  return (
    <>
      <div className="print:hidden">
        <PageHeader titulo={concluida ? 'Comprovante de compra' : `Pedido #${c.id_transacao}`} voltar={{ to: '/minhas-compras', label: 'Minhas compras' }}
          acoes={concluida && (
            <>
              <ButtonLink to={`/minhas-compras/${c.id_transacao}/certificado`}><Icone nome="folha" className="h-4 w-4" />Certificado de compensação</ButtonLink>
              <Button variant="secondary" onClick={() => window.print()}><Icone nome="download" className="h-4 w-4" />Imprimir / salvar PDF</Button>
            </>
          )} />
        {decidido === 'CONCLUIDA' && (
          <div className="mb-4"><Alert tipo="sucesso">Compra aprovada pelo Auditor! Os créditos já estão na sua carteira e a compra foi gravada no ledger com HASH. Abra o certificado de compensação para ver o QR Code.</Alert></div>
        )}
        {decidido === 'CANCELADA' && <div className="mb-4"><Alert>O Auditor reprovou este pedido. Veja o parecer abaixo.</Alert></div>}
        {pendente && (
          <p className="mb-4 flex items-center gap-2 text-sm text-slate-600">
            <span className="relative flex h-2.5 w-2.5"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-amber-400 opacity-75" /><span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-amber-500" /></span>
            Ao vivo: esta página se atualiza sozinha quando o Auditor decidir.
          </p>
        )}
        {params.get('novo') && c.status === 'PENDENTE' && (
          <div className="mb-4"><Alert tipo="sucesso">Pedido enviado! Ele está em auditoria. Os créditos entram na sua carteira quando o Auditor aprovar.</Alert></div>
        )}
      </div>

      <Card className="print:border-0 print:shadow-none">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-5">
          <div className="flex items-center gap-3">
            <img src="/favicon.svg" alt="" className="h-10 w-10" />
            <div>
              <p className="text-lg font-bold text-brand-800">CarbonTrace</p>
              <p className="text-xs text-slate-500">Mercado de carbono rastreável</p>
            </div>
          </div>
          <div className="text-right">
            <p className="text-xs uppercase tracking-wide text-slate-500">{concluida ? 'Comprovante' : 'Pedido'} nº</p>
            <p className="font-mono text-lg font-semibold">#{String(c.id_transacao).padStart(6, '0')}</p>
            <StatusBadge valor={c.status} />
          </div>
        </div>

        <div className="py-5"><EtapasCompra transacao={c} /></div>

        <div className="space-y-6 border-t border-slate-100 pt-5">
          <Dados colunas={3} itens={[
            { rotulo: 'Comprador', valor: c.empresa_destino.razao_social },
            { rotulo: 'Vendedor', valor: c.empresa_origem.razao_social },
            { rotulo: 'Data do pedido', valor: dataHora(c.data_transacao) },
            { rotulo: 'Solicitado por', valor: c.solicitante.nome },
            { rotulo: 'Auditoria', valor: auditoria ? `${auditoria.resultado === 'APROVADA' ? 'Aprovada' : 'Reprovada'} por ${auditoria.auditor.nome}` : 'Aguardando o Auditor' },
            { rotulo: 'Data da auditoria', valor: auditoria ? dataHora(auditoria.data_auditoria) : '—' },
          ]} />

          <div className="overflow-x-auto">
            <table className="min-w-full text-sm">
              <thead><tr className="border-b border-slate-200"><th className="th pl-0">Projeto / crédito</th><th className="th text-right">Quantidade</th><th className="th text-right">Preço/tCO₂e</th><th className="th pr-0 text-right">Subtotal</th></tr></thead>
              <tbody>
                {c.itens.map((i) => (
                  <tr key={i.id_credito} className="border-b border-slate-100">
                    <td className="td pl-0">
                      <Link to={`/projetos/${i.credito.id_projeto}`} className="font-medium text-slate-800 hover:text-brand-700">{i.credito.projeto.nome}</Link>
                      <p className="text-xs text-slate-500">{tipoProjeto(i.credito.projeto.tipo)}{i.credito.projeto.certificadora ? ` · ${i.credito.projeto.certificadora.nome}` : ''}</p>
                      <p className="font-mono text-xs text-slate-500">Rastreabilidade: {i.credito.codigo_rastreabilidade}</p>
                    </td>
                    <td className="td text-right">{toneladas(i.quantidade)}</td>
                    <td className="td text-right">{moeda(i.preco_unitario)}</td>
                    <td className="td pr-0 text-right">{moeda(totalCompra(i.quantidade, i.preco_unitario ?? 0))}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot><tr><td className="td pl-0 font-semibold" colSpan={3}>Total</td><td className="td pr-0 text-right text-base font-bold text-brand-700">{moeda(c.valor_total)}</td></tr></tfoot>
            </table>
          </div>

          {concluida && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <p className="label">HASH do ledger (SHA-256)</p>
              {registro.carregando ? <Carregando texto="Buscando o registro…" /> : hash ? <Hash valor={hash} completo /> : <p className="text-sm text-slate-500">Registro não encontrado.</p>}
              <p className="mt-2 text-xs text-slate-500">Este HASH é calculado com o HASH da compra anterior e os dados desta compra. Qualquer alteração nos dados muda o valor e quebra a cadeia.</p>
              <div className="mt-3 flex flex-wrap items-center gap-3 print:hidden">
                <Button variant="secondary" onClick={conferir} disabled={acao.enviando}><Icone nome="escudo" className="h-4 w-4" />Conferir integridade</Button>
                {acao.erro && <span className="text-sm text-rose-600">{acao.erro}</span>}
                {conferido && (conferido.integro
                  ? <span className="flex items-center gap-1 text-sm font-medium text-emerald-700"><Icone nome="check" className="h-4 w-4" />Íntegro: o HASH recalculado confere com o gravado.</span>
                  : <span className="text-sm font-medium text-rose-700">Divergência: {conferido.motivos.join('; ')}</span>)}
              </div>
            </div>
          )}
          {concluida && <p className="text-center text-xs text-slate-400">Documento gerado pelo CarbonTrace em {new Date().toLocaleString('pt-BR')}. Projeto acadêmico; não tem valor fiscal.</p>}
        </div>
      </Card>
    </>
  )
}
