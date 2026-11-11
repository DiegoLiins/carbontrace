import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Abas, Alert, Card, Carregando, Hash, PageHeader, Stat, Tabela, Vazio } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { transacoesService } from '../services/transacoes'
import { dataHora, moeda, toneladas } from '../utils/format'

type Filtro = 'todas' | 'compras' | 'vendas'

export default function Transacoes() {
  const { usuario, tem } = useAuth()
  const global = tem('ADMIN', 'AUDITOR')
  const { dados, erro, carregando } = useApi('transacoes', transacoesService.listar)
  const [filtro, setFiltro] = useState<Filtro>('todas')

  const lista = (dados ?? []).filter((t) => filtro === 'todas' || (filtro === 'compras' ? t.comprador.id === usuario?.id : t.vendedor.id === usuario?.id))
  const volume = lista.reduce((s, t) => s + Number(t.valor_total), 0)
  const tons = lista.reduce((s, t) => s + Number(t.toneladas_co2), 0)

  return (
    <>
      <PageHeader titulo="Histórico de transações" subtitulo={global ? 'Todas as transações registradas na plataforma.' : 'Suas compras e vendas de créditos.'} />
      {!global && (
        <Abas<Filtro> ativa={filtro} onTrocar={setFiltro} abas={[
          { id: 'todas', rotulo: 'Todas', contador: dados?.length },
          { id: 'compras', rotulo: 'Compras', contador: dados?.filter((t) => t.comprador.id === usuario?.id).length },
          { id: 'vendas', rotulo: 'Vendas', contador: dados?.filter((t) => t.vendedor.id === usuario?.id).length },
        ]} />
      )}
      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <Stat label="Transações" valor={lista.length} icone="setas" />
        <Stat label="Toneladas negociadas" valor={toneladas(tons)} icone="globo" tom="azul" />
        <Stat label="Valor total" valor={moeda(volume)} icone="moeda" tom="ambar" />
      </div>
      <Card>
        {erro && <Alert>{erro}</Alert>}
        {carregando && !dados ? <Carregando /> : lista.length === 0 ? <Vazio icone="setas">Nenhuma transação.</Vazio> : (
          <Tabela colunas={['Data', 'Crédito / projeto', 'Vendedor', 'Comprador', 'Toneladas', 'Preço/t', 'Total', 'HASH']}>
            {lista.map((t) => (
              <tr key={t.id} className="hover:bg-slate-50">
                <td className="td pl-5 whitespace-nowrap">{dataHora(t.criado_em)}</td>
                <td className="td">
                  <Link to={`/creditos/${t.credito.id}`} className="font-mono text-xs text-brand-700 hover:underline">{t.credito.codigo_serial}</Link>
                  <p className="text-xs text-slate-500">{t.credito.projeto.nome}</p>
                </td>
                <td className="td">{t.vendedor.nome}</td>
                <td className="td">{t.comprador.nome}</td>
                <td className="td whitespace-nowrap">{toneladas(t.toneladas_co2)}</td>
                <td className="td">{moeda(t.preco_tonelada)}</td>
                <td className="td font-semibold">{moeda(t.valor_total)}</td>
                <td className="td pr-5"><Hash valor={t.hash_registro} /></td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
    </>
  )
}
