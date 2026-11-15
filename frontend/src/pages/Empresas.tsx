import { Alert, Button, Card, Carregando, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { organizacoesService } from '../services'
import type { StatusEmpresa } from '../types'
import { data } from '../utils/format'

export default function Empresas() {
  const lista = useApi('empresas', () => organizacoesService.empresas())
  const acao = useAcao()
  const mudar = async (id: number, status: StatusEmpresa) => {
    if (await acao.executar(() => organizacoesService.atualizarEmpresa(id, { status }))) lista.recarregar()
  }
  return (
    <>
      <PageHeader titulo="Empresas" subtitulo="Empresas criadas no autocadastro começam PENDENTES. Só empresas ATIVAS cadastram projetos, anunciam e compram." />
      <Card>
        {(lista.erro || acao.erro) && <Alert>{lista.erro ?? acao.erro}</Alert>}
        {lista.carregando ? <Carregando /> : !lista.dados?.length ? <Vazio>Nenhuma empresa.</Vazio> : (
          <Tabela colunas={['Razão social', 'CNPJ', 'Cadastro', 'Status', '']}>
            {lista.dados.map((e) => (
              <tr key={e.id_empresa}>
                <td className="td pl-5 font-medium">{e.razao_social}</td>
                <td className="td font-mono text-xs">{e.cnpj}</td>
                <td className="td">{data(e.data_cadastro)}</td>
                <td className="td"><StatusBadge valor={e.status} /></td>
                <td className="td pr-5"><span className="flex gap-2">
                  {e.status !== 'ATIVA' && <Button variant="ghost" onClick={() => mudar(e.id_empresa, 'ATIVA')}>Ativar</Button>}
                  {e.status === 'ATIVA' && <Button variant="ghost" onClick={() => mudar(e.id_empresa, 'INATIVA')}>Desativar</Button>}
                </span></td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
    </>
  )
}
