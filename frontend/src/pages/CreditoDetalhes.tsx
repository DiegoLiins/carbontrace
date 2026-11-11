import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert, Badge, Button, Card, Carregando, Dados, Hash, Icone, PageHeader } from '../components/ui'
import { ComprarCreditoModal, OfertarCreditoModal, ValidarCreditoModal } from '../components/creditos/ModaisCredito'
import { StatusCredito } from '../components/creditos/StatusCredito'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { auditoriaService } from '../services/auditoria'
import { creditosService } from '../services/creditos'
import { transacoesService } from '../services/transacoes'
import { dataHora, moeda, TIPOS, toneladas, valorTotal } from '../utils/format'
import type { Credito } from '../types'

type Acao = 'validar' | 'ofertar' | 'comprar' | null

function Etapa({ feita, titulo, detalhe, ultima }: { feita: boolean; titulo: string; detalhe?: React.ReactNode; ultima?: boolean }) {
  return (
    <li className="relative flex gap-4 pb-6">
      {!ultima && <span className={`absolute left-[11px] top-6 h-full w-0.5 ${feita ? 'bg-brand-300' : 'bg-slate-200'}`} />}
      <span className={`relative z-10 flex h-6 w-6 shrink-0 items-center justify-center rounded-full ${feita ? 'bg-brand-600 text-white' : 'border-2 border-slate-300 bg-white'}`}>
        {feita && <Icone nome="check" className="h-3.5 w-3.5" />}
      </span>
      <div className="-mt-0.5">
        <p className={`text-sm font-semibold ${feita ? 'text-slate-800' : 'text-slate-400'}`}>{titulo}</p>
        {detalhe && <div className="text-xs text-slate-500">{detalhe}</div>}
      </div>
    </li>
  )
}

export default function CreditoDetalhes() {
  const id = Number(useParams().id)
  const { usuario, tem } = useAuth()
  const credito = useApi(`credito-${id}`, () => creditosService.obter(id))
  const c = credito.dados
  const validacao = useApi(c && c.status !== 'PENDENTE' ? `validacao-${id}` : null, () => creditosService.obterValidacao(id))
  const transacao = useApi(c?.status === 'VENDIDO' ? `transacao-credito-${id}` : null, async () => (await transacoesService.listar()).find((t) => t.credito.id === id) ?? null)
  const verificacao = useApi(`verificacao-${id}`, () => auditoriaService.verificar('CREDITO', id))
  const v = validacao.dados
  const t = transacao.dados
  const verificacaoValidacao = useApi(v ? `verificacao-validacao-${v.id}` : null, () => auditoriaService.verificar('VALIDACAO', v!.id))
  const verificacaoTransacao = useApi(t ? `verificacao-transacao-${t.id}` : null, () => auditoriaService.verificar('TRANSACAO', t!.id))
  const [acao, setAcao] = useState<Acao>(null)
  const [msg, setMsg] = useState<{ tipo: 'sucesso' | 'erro'; texto: string } | null>(null)

  if (credito.erro) return <Alert>{credito.erro}</Alert>
  if (!c) return <Carregando />

  const proprietario = c.proprietario.id === usuario?.id
  const podeValidar = tem('AUDITOR') && c.status === 'PENDENTE'
  const podeOfertar = proprietario && c.status === 'VALIDADO' && !c.a_venda
  const podeRetirar = proprietario && c.status === 'VALIDADO' && c.a_venda
  const podeComprar = tem('COMPRADOR') && !proprietario && c.status === 'VALIDADO' && c.a_venda

  function concluir(texto: string) {
    setAcao(null)
    setMsg({ tipo: 'sucesso', texto })
    credito.recarregar()
    verificacao.recarregar()
  }

  async function retirar(cr: Credito) {
    try {
      await creditosService.retirarOferta(cr.id)
      concluir('Oferta retirada do marketplace.')
    } catch (e) {
      setMsg({ tipo: 'erro', texto: (e as Error).message })
    }
  }

  return (
    <>
      <PageHeader titulo={<span className="font-mono text-xl">{c.codigo_serial}</span>} etiqueta={<StatusCredito credito={c} />}
        voltar={{ to: tem('COMPRADOR') && !proprietario ? '/mercado' : '/creditos', label: tem('COMPRADOR') && !proprietario ? 'Marketplace' : 'Créditos' }}
        subtitulo={<>Origem: <Link to={`/projetos/${c.projeto.id}`} className="font-medium text-brand-700 hover:underline">{c.projeto.nome}</Link> · {TIPOS[c.projeto.tipo]}</>}
        acoes={<>
          {podeValidar && <Button onClick={() => setAcao('validar')}><Icone nome="escudo" className="h-4 w-4" />Validar</Button>}
          {podeOfertar && <Button onClick={() => setAcao('ofertar')}><Icone nome="loja" className="h-4 w-4" />Ofertar</Button>}
          {podeRetirar && <Button variant="secondary" onClick={() => retirar(c)}>Retirar oferta</Button>}
          {podeComprar && <Button onClick={() => setAcao('comprar')}><Icone nome="loja" className="h-4 w-4" />Comprar</Button>}
        </>} />
      {msg && <div className="mb-4"><Alert tipo={msg.tipo}>{msg.texto}</Alert></div>}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Card title="Dados do crédito">
            <Dados colunas={3} itens={[
              { rotulo: 'Quantidade', valor: <span className="text-lg font-bold">{toneladas(c.toneladas_co2)}</span> },
              { rotulo: 'Ano de referência', valor: c.ano_referencia },
              { rotulo: 'Proprietário atual', valor: c.proprietario.nome },
              { rotulo: 'Preço por tonelada', valor: c.preco_tonelada ? moeda(c.preco_tonelada) : '—' },
              { rotulo: 'Valor do lote', valor: c.preco_tonelada ? moeda(valorTotal(c.preco_tonelada, c.toneladas_co2)) : '—' },
              { rotulo: 'Registrado em', valor: dataHora(c.criado_em) },
            ]} />
          </Card>

          <Card title="Validação" subtitle="Parecer do auditor independente">
            {c.status === 'PENDENTE' ? <p className="text-sm text-slate-500">Aguardando validação de um auditor. Enquanto isso, o crédito não pode ser comercializado.</p> : v ? (
              <div className="space-y-3 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge valor={v.resultado}>{v.resultado === 'APROVADO' ? 'Aprovado' : 'Rejeitado'}</Badge>
                  <span className="text-slate-600">por <strong>{v.auditor.nome}</strong> em {dataHora(v.criado_em)}</span>
                </div>
                {v.parecer && <blockquote className="rounded-xl border-l-4 border-brand-300 bg-slate-50 p-3 text-slate-700">{v.parecer}</blockquote>}
                <p className="text-xs text-slate-500">HASH da validação: <Hash valor={v.hash_registro} /></p>
              </div>
            ) : <Carregando />}
          </Card>

          {t && (
            <Card title="Transação" subtitle="Venda registrada de forma definitiva">
              <Dados colunas={3} itens={[
                { rotulo: 'Vendedor', valor: t.vendedor.nome },
                { rotulo: 'Comprador', valor: t.comprador.nome },
                { rotulo: 'Data', valor: dataHora(t.criado_em) },
                { rotulo: 'Preço/t', valor: moeda(t.preco_tonelada) },
                { rotulo: 'Total', valor: <strong>{moeda(t.valor_total)}</strong> },
                { rotulo: 'HASH', valor: <Hash valor={t.hash_registro} /> },
              ]} />
            </Card>
          )}
        </div>

        <div className="space-y-6">
          <Card title="Ciclo de vida">
            <ol>
              <Etapa feita titulo="Geração registrada" detalhe={dataHora(c.criado_em)} />
              <Etapa feita={c.status !== 'PENDENTE'} titulo={c.status === 'REJEITADO' ? 'Rejeitado na validação' : 'Validado por auditor'} detalhe={v && dataHora(v.criado_em)} />
              <Etapa feita={c.a_venda || c.status === 'VENDIDO'} titulo={c.status === 'VENDIDO' ? 'Ofertado no marketplace' : 'À venda no marketplace'} detalhe={c.status === 'VALIDADO' && !c.a_venda ? 'Sem oferta ativa no momento' : undefined} />
              <Etapa feita={c.status === 'VENDIDO'} titulo="Vendido" detalhe={t && dataHora(t.criado_em)} ultima />
            </ol>
          </Card>
          <Card title="Integridade" subtitle="Verificação do HASH em código">
            {verificacao.erro ? <Alert>{verificacao.erro}</Alert> : !verificacao.dados ? <Carregando texto="Verificando…" /> : (
              <div className="space-y-3 text-sm">
                <div className={`flex items-center gap-3 rounded-xl p-3 ${verificacao.dados.integro ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800'}`}>
                  <Icone nome={verificacao.dados.integro ? 'escudo' : 'alerta'} className="h-6 w-6" />
                  <p className="font-semibold">{verificacao.dados.integro ? 'Registro íntegro' : 'Registro divergente'}</p>
                </div>
                <div><p className="label">HASH armazenado</p><Hash valor={verificacao.dados.hash_armazenado} completo /></div>
                <div><p className="label">HASH recalculado</p>{verificacao.dados.hash_recalculado ? <Hash valor={verificacao.dados.hash_recalculado} completo /> : '—'}</div>
                <p className="text-xs text-slate-500">Encadeamento: {verificacao.dados.encadeamento_ok ? 'OK' : 'quebrado'}</p>
                {[{ rotulo: 'Validação', r: verificacaoValidacao }, { rotulo: 'Transação', r: verificacaoTransacao }].filter((x) => x.r.dados || x.r.erro).map((x) => (
                  <div key={x.rotulo} className="flex items-center justify-between border-t border-slate-100 pt-2 text-xs">
                    <span className="text-slate-600">{x.rotulo} vinculada</span>
                    {x.r.erro ? <span className="text-rose-700">{x.r.erro}</span> : <Badge valor={x.r.dados!.integro ? 'INTEGRO' : 'DIVERGENTE'}>{x.r.dados!.integro ? 'Íntegra' : 'Divergente'}</Badge>}
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>

      {acao === 'validar' && <ValidarCreditoModal credito={c} onFechar={() => setAcao(null)} onOk={concluir} />}
      {acao === 'ofertar' && <OfertarCreditoModal credito={c} onFechar={() => setAcao(null)} onOk={concluir} />}
      {acao === 'comprar' && <ComprarCreditoModal credito={c} onFechar={() => setAcao(null)} onOk={concluir} />}
    </>
  )
}
