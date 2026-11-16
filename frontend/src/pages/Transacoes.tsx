import { useState } from 'react'
import { Abas, Alert, Button, Card, Carregando, PageHeader, Vazio } from '../components/ui'
import { TabelaTransacoes } from '../components/TabelaTransacoes'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { transacoesService } from '../services'

type Aba = '' | 'PENDENTE' | 'CONCLUIDA' | 'CANCELADA'

export default function Transacoes() {
  const { usuario, tem } = useAuth()
  const [aba, setAba] = useState<Aba>('')
  const [papel, setPapel] = useState<'' | 'compras' | 'vendas'>('')
  const lista = useApi(`t${aba}-${papel}`, () => transacoesService.listar(aba || undefined, papel || undefined))
  const acao = useAcao()
  return (
    <>
      <PageHeader titulo="Transações" subtitulo="Compras e transferências da sua empresa. Toda transação passa pela aprovação de um auditor antes de ser concluída." />
      <Abas ativa={aba} onTrocar={setAba} abas={[{ id: '', rotulo: 'Todas' }, { id: 'PENDENTE', rotulo: 'Pendentes' }, { id: 'CONCLUIDA', rotulo: 'Concluídas' }, { id: 'CANCELADA', rotulo: 'Canceladas' }]} />
      {tem('VENDEDOR', 'COMPRADOR') && (
        <Abas ativa={papel} onTrocar={setPapel} abas={[{ id: '', rotulo: 'Compras e vendas' }, { id: 'compras', rotulo: 'Minhas compras' }, { id: 'vendas', rotulo: 'Minhas vendas' }]} />
      )}
      <Card>
        {(lista.erro || acao.erro) && <Alert>{lista.erro ?? acao.erro}</Alert>}
        {lista.carregando ? <Carregando /> : !lista.dados?.length ? <Vazio icone="setas">Nenhuma transação.</Vazio> : (
          <TabelaTransacoes itens={lista.dados} acoes={(t) => t.status === 'PENDENTE' && t.solicitante.id_usuario === usuario?.id_usuario && (
            <Button variant="ghost" disabled={acao.enviando} onClick={async () => { if (await acao.executar(() => transacoesService.cancelar(t.id_transacao))) lista.recarregar() }}>Cancelar</Button>
          )} />
        )}
      </Card>
    </>
  )
}
