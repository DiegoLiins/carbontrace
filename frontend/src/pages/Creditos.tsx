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
  const creditos = useApi('creditos', () => creditosService.listar())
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
      <Card title="Créditos emitidos">
        {creditos.erro && <Alert>{creditos.erro}</Alert>}
        {creditos.carregando ? <Carregando /> : !creditos.dados?.length ? <Vazio>Nenhum crédito emitido.</Vazio> : (
          <Tabela colunas={['Código', 'Projeto', 'Origem', 'Quantidade emitida', 'Emissão', 'Status']}>
            {creditos.dados.map((c) => (
              <tr key={c.id_credito}>
                <td className="td pl-5"><Link className="font-mono text-xs text-brand-700 hover:underline" to={`/creditos/${c.id_credito}`}>{c.codigo_rastreabilidade}</Link></td>
                <td className="td">{c.projeto.nome}</td>
                <td className="td">{status(c.origem_emissao)}</td>
                <td className="td">{toneladas(c.quantidade_tco2e)}</td>
                <td className="td">{data(c.data_emissao)}</td>
                <td className="td pr-5"><StatusBadge valor={c.validacao === 'PENDENTE' ? 'PENDENTE_VALIDACAO' : c.status} /></td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
    </>
  )
}
