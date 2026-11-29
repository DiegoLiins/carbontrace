import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, ButtonLink, Card, Carregando, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { projetosService } from '../services'
import type { StatusProjeto } from '../types'
import { STATUS, tipoProjeto } from '../utils/format'

const FILTROS: StatusProjeto[] = ['EM_ANALISE', 'AGUARDANDO_CERTIFICACAO', 'APROVADO', 'REJEITADO', 'SUSPENSO']

export default function Projetos() {
  const { tem } = useAuth()
  const [busca, setBusca] = useState('')
  const [status, setStatus] = useState<StatusProjeto | ''>('')
  const { dados, erro, carregando } = useApi(`${busca}|${status}`, () => projetosService.listar({ busca, status }))
  return (
    <>
      <PageHeader titulo="Projetos ambientais" subtitulo="Projetos pertencem a empresas e são avaliados por uma certificadora antes de emitir créditos."
        acoes={tem('VENDEDOR') && <ButtonLink to="/projetos/novo">Novo projeto</ButtonLink>} />
      <Card>
        <div className="mb-4 flex flex-wrap gap-3">
          <input className="input max-w-xs" placeholder="Buscar por nome ou local" value={busca} onChange={(e) => setBusca(e.target.value)} />
          <select className="input max-w-xs" value={status} onChange={(e) => setStatus(e.target.value as StatusProjeto | '')}>
            <option value="">Todos os status</option>
            {FILTROS.map((s) => <option key={s} value={s}>{STATUS[s]}</option>)}
          </select>
        </div>
        {erro && <Alert>{erro}</Alert>}
        {carregando ? <Carregando /> : !dados?.length ? <Vazio>Nenhum projeto encontrado.</Vazio> : (
          <Tabela colunas={['Projeto', 'Tipo', 'Empresa', 'Status']}>
            {dados.map((p) => (
              <tr key={p.id_projeto}>
                <td className="td pl-5"><Link className="font-medium text-brand-700 hover:underline" to={`/projetos/${p.id_projeto}`}>{p.nome}</Link></td>
                <td className="td">{tipoProjeto(p.tipo)}</td>
                <td className="td">{p.empresa.razao_social}</td>
                <td className="td pr-5"><StatusBadge valor={p.status} /></td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
    </>
  )
}
