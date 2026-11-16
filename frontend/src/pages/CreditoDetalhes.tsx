import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Dados, Field, Modal, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService, organizacoesService, transacoesService, validacaoService } from '../services'
import { data, dataHora, moeda, status, toneladas } from '../utils/format'

export default function CreditoDetalhes() {
  const id = Number(useParams().id)
  const { usuario, tem } = useAuth()
  const acao = useAcao()
  const c = useApi(`c${id}`, () => creditosService.obter(id))
  const ofertas = useApi(`o${id}`, () => creditosService.ofertas(id))
  const carteira = useApi(usuario?.id_empresa ? `cart${id}` : null, creditosService.carteira)
  const validacoes = useApi(`v${id}`, () => validacaoService.doCredito(id))
  const empresas = useApi(tem('VENDEDOR', 'COMPRADOR') ? 'empresas' : null, organizacoesService.empresasAtivas)
  const [modal, setModal] = useState<'oferta' | 'transf' | null>(null)
  const [f, setF] = useState<Record<string, string>>({})
  const [ok, setOk] = useState<string | null>(null)
  const campo = (k: string) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })

  if (c.carregando) return <Carregando />
  if (c.erro || !c.dados) return <Alert>{c.erro ?? 'Crédito não encontrado'}</Alert>
  const cred = c.dados
  const saldo = carteira.dados?.find((x) => x.credito.id_credito === id)
  const temSaldo = !!saldo && Number(saldo.quantidade_disponivel) > 0 && cred.status !== 'CANCELADO'
  const recarregar = () => { c.recarregar(); ofertas.recarregar(); carteira.recarregar() }

  async function salvar(e: FormEvent) {
    e.preventDefault()
    const r = modal === 'oferta'
      ? await acao.executar(() => creditosService.criarOferta({ id_credito: id, quantidade: f.qtd, preco_tco2e: f.preco }))
      : await acao.executar(() => transacoesService.transferir({ id_credito: id, id_empresa_destino: Number(f.destino), quantidade: f.qtd, descricao: f.descricao }))
    if (r) {
      setOk(modal === 'oferta' ? 'Anúncio publicado no marketplace.' : 'Transferência criada como PENDENTE; aguarda o auditor.')
      setModal(null); setF({}); recarregar()
    }
  }

  return (
    <>
      <PageHeader titulo={<span className="font-mono">{cred.codigo_rastreabilidade}</span>} etiqueta={<StatusBadge valor={cred.validacao === 'PENDENTE' ? 'PENDENTE_VALIDACAO' : cred.status} />}
        voltar={{ to: '/creditos', label: 'Créditos' }}
        acoes={temSaldo && tem('VENDEDOR', 'COMPRADOR') && (
          <>
            {tem('VENDEDOR') && <Button onClick={() => { setModal('oferta'); acao.setErro(null) }}>Anunciar</Button>}
            <Button variant="secondary" onClick={() => { setModal('transf'); acao.setErro(null) }}>Transferir</Button>
          </>
        )} />
      {ok && <div className="mb-4"><Alert tipo="sucesso">{ok}</Alert></div>}
      {acao.erro && !modal && <div className="mb-4"><Alert>{acao.erro}</Alert></div>}
      <Card title="Lote de crédito" className="mb-6">
        <Dados colunas={3} itens={[
          { rotulo: 'Projeto', valor: <Link className="text-brand-700 hover:underline" to={`/projetos/${cred.id_projeto}`}>{cred.projeto.nome}</Link> },
          { rotulo: 'Empresa emissora', valor: cred.projeto.empresa.razao_social },
          { rotulo: 'Origem', valor: status(cred.origem_emissao) + (cred.id_monitoramento ? ` #${cred.id_monitoramento}` : '') },
          { rotulo: 'Quantidade emitida', valor: toneladas(cred.quantidade_tco2e) },
          { rotulo: 'Data de emissão', valor: data(cred.data_emissao) },
          { rotulo: 'Saldo da sua empresa', valor: saldo ? toneladas(saldo.quantidade_disponivel) : '—' },
        ]} />
        {tem('ADMINISTRADOR') && cred.status !== 'CANCELADO' && (
          <Button variant="danger" className="mt-4" onClick={async () => { if (await acao.executar(() => creditosService.cancelar(id))) recarregar() }}>Cancelar crédito</Button>
        )}
      </Card>
      {cred.validacao === 'PENDENTE' && (
        <div className="mb-4"><Alert tipo="aviso">Saldo bloqueado: este crédito só pode ser anunciado ou transferido depois da validação do auditor.</Alert></div>
      )}
      {!!validacoes.dados?.length && (
        <Card title="Validação do auditor" className="mb-6">
          <ul className="space-y-3">
            {validacoes.dados.map((v) => (
              <li key={v.id_log} className="text-sm">
                <StatusBadge valor={v.detalhes?.decisao ?? v.acao} /> <span className="text-slate-500">{dataHora(v.data_hora)} · {v.usuario?.nome ?? '—'}</span>
                <p className="mt-1 text-slate-700">{v.detalhes?.justificativa}</p>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <Card title="Anúncios deste crédito">
        {!ofertas.dados?.length ? <Vazio>Nenhum anúncio ativo.</Vazio> : (
          <Tabela colunas={['Vendedor', 'Restante', 'Preço por tCO₂e', 'Publicado em', '']}>
            {ofertas.dados.map((o) => (
              <tr key={o.id_oferta}>
                <td className="td pl-5">{o.empresa.razao_social}</td>
                <td className="td">{toneladas(o.quantidade_restante)} de {toneladas(o.quantidade_ofertada)}</td>
                <td className="td">{moeda(o.preco_tco2e)}</td>
                <td className="td text-xs">{dataHora(o.criado_em)}</td>
                <td className="td pr-5">{o.id_empresa === usuario?.id_empresa && (
                  <Button variant="ghost" onClick={async () => { if (await acao.executar(() => creditosService.cancelarOferta(o.id_oferta))) recarregar() }}>Retirar</Button>
                )}</td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
      <Modal aberto={modal !== null} onFechar={() => setModal(null)} titulo={modal === 'oferta' ? 'Anunciar no marketplace' : 'Transferir para outra empresa'}>
        <form onSubmit={salvar} className="space-y-4">
          {acao.erro && <Alert>{acao.erro}</Alert>}
          <p className="text-sm text-slate-600">Saldo disponível: {toneladas(saldo?.quantidade_disponivel)}. Anúncios ativos já comprometem parte do saldo.</p>
          <Field label="Quantidade (tCO₂e)"><input className="input" type="number" step="0.0001" min="0.0001" required onChange={campo('qtd')} /></Field>
          {modal === 'oferta' ? (
            <Field label="Preço por tCO₂e (R$)"><input className="input" type="number" step="0.01" min="0.01" required onChange={campo('preco')} /></Field>
          ) : (
            <>
              <Field label="Empresa de destino">
                <select className="input" required value={f.destino ?? ''} onChange={campo('destino')}>
                  <option value="">Selecione…</option>
                  {empresas.dados?.filter((e) => e.id_empresa !== usuario?.id_empresa).map((e) => <option key={e.id_empresa} value={e.id_empresa}>{e.razao_social}</option>)}
                </select>
              </Field>
              <Field label="Descrição"><input className="input" onChange={campo('descricao')} /></Field>
            </>
          )}
          <Button type="submit" disabled={acao.enviando}>Confirmar</Button>
        </form>
      </Modal>
    </>
  )
}
