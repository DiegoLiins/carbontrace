import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Card, Carregando, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService } from '../services'
import { data, status, toneladas } from '../utils/format'

export default function Creditos() {
  const { usuario } = useAuth()
  const comEmpresa = !!usuario?.id_empresa
  const carteira = useApi(comEmpresa ? 'carteira' : null, creditosService.carteira)
  const [origem, setOrigem] = useState('')
  const [situacao, setSituacao] = useState('')
  const [disponiveis, setDisponiveis] = useState(false)
  const filtros = { origem, situacao, disponiveis: disponiveis || undefined }
  const creditos = useApi(`creditos-${origem}-${situacao}-${disponiveis}`, () => creditosService.listar(filtros))
  return (
    <>
      <PageHeader titulo="Créditos e carteira" subtitulo="Cada crédito é um lote emitido para um projeto, medido em tCO₂e. A carteira mostra o saldo da sua empresa em cada lote." />
      {comEmpresa && (
        <Card title="Carteira da empresa" subtitle={usuario?.empresa?.razao_social} className="mb-6">
          {carteira.erro && <Alert>{carteira.erro}</Alert>}
          {carteira.carregando ? <Carregando /> : !carteira.dados?.length ? <Vazio>Sua empresa ainda não tem saldo.</Vazio> : (
            <Tabela colunas={['Crédito', 'Projeto', 'Saldo disponível', 'Bloqueado (aguardando auditor)', 'Atualizado em']}>
              {carteira.dados.map((c) => (
                <tr key={c.id_carteira_credito}>
                  <td className="td pl-5"><Link className="font-mono text-xs text-brand-700 hover:underline" to={`/creditos/${c.credito.id_credito}`}>{c.credito.codigo_rastreabilidade}</Link></td>
                  <td className="td">{c.credito.projeto.nome}</td>
                  <td className="td font-semibold">{toneladas(c.quantidade_disponivel)}</td>
                  <td className="td">{Number(c.quantidade_bloqueada) > 0 ? toneladas(c.quantidade_bloqueada) : '—'}</td>
                  <td className="td pr-5">{data(c.atualizado_em)}</td>
                </tr>
              ))}
            </Tabela>
          )}
        </Card>
      )}
      <Card title="Créditos emitidos" subtitle="Só créditos validados pelo auditor, não cancelados e com saldo livre podem ser comercializados.">
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <select className="input max-w-xs" aria-label="Origem" value={origem} onChange={(e) => setOrigem(e.target.value)}>
            <option value="">Todas as origens</option>
            {['APROVACAO_PROJETO', 'MONITORAMENTO'].map((o) => <option key={o} value={o}>{status(o)}</option>)}
          </select>
          <select className="input max-w-xs" aria-label="Situação" value={situacao} onChange={(e) => setSituacao(e.target.value)}>
            <option value="">Todas as situações</option>
            {['PENDENTE_VALIDACAO', 'VALIDADO', 'REPROVADO', 'CANCELADO'].map((s) => <option key={s} value={s}>{status(s)}</option>)}
          </select>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" checked={disponiveis} onChange={(e) => setDisponiveis(e.target.checked)} /> Só disponíveis para venda
          </label>
        </div>
        {creditos.erro && <Alert>{creditos.erro}</Alert>}
        {creditos.carregando ? <Carregando /> : !creditos.dados?.length ? <Vazio>Nenhum crédito encontrado.</Vazio> : (
          <Tabela colunas={['Código', 'Projeto', 'Origem', 'Quantidade emitida', 'Emissão', 'Situação', 'Status no banco']}>
            {creditos.dados.map((c) => (
              <tr key={c.id_credito}>
                <td className="td pl-5"><Link className="font-mono text-xs text-brand-700 hover:underline" to={`/creditos/${c.id_credito}`}>{c.codigo_rastreabilidade}</Link></td>
                <td className="td">{c.projeto.nome}</td>
                <td className="td">{status(c.origem_emissao)}</td>
                <td className="td">{toneladas(c.quantidade_tco2e)}</td>
                <td className="td">{data(c.data_emissao)}</td>
                <td className="td"><StatusBadge valor={c.situacao ?? c.status} /></td>
                <td className="td pr-5 text-xs text-slate-500">{status(c.status)}</td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
    </>
  )
}
