import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Badge, ButtonLink, Card, Carregando, Icone, PageHeader, Vazio } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { projetosService, type FiltrosProjeto } from '../services/projetos'
import { numero, TIPOS } from '../utils/format'

export default function Projetos() {
  const { tem } = useAuth()
  const [f, setF] = useState<FiltrosProjeto>({ busca: '', tipo: '', status: '', meus: false })
  const { dados, erro, carregando } = useApi(JSON.stringify(f), () => projetosService.listar(f))
  const podeCriar = tem('VENDEDOR', 'ADMIN')

  return (
    <>
      <PageHeader titulo="Projetos ambientais" subtitulo="Projetos que reduzem ou removem emissões de gases de efeito estufa e originam os créditos da plataforma."
        acoes={podeCriar && <ButtonLink to="/projetos/novo"><Icone nome="mais" className="h-4 w-4" />Novo projeto</ButtonLink>} />
      <Card className="mb-6">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative w-full sm:w-72">
            <Icone nome="busca" className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input className="input pl-9" placeholder="Buscar por nome…" value={f.busca} onChange={(e) => setF({ ...f, busca: e.target.value })} />
          </div>
          <select className="input w-full sm:w-56" value={f.tipo} onChange={(e) => setF({ ...f, tipo: e.target.value as FiltrosProjeto['tipo'] })} aria-label="Tipo">
            <option value="">Todos os tipos</option>
            {Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <select className="input w-full sm:w-40" value={f.status} onChange={(e) => setF({ ...f, status: e.target.value as FiltrosProjeto['status'] })} aria-label="Situação">
            <option value="">Todas as situações</option>
            <option value="ATIVO">Ativos</option>
            <option value="INATIVO">Inativos</option>
          </select>
          {podeCriar && (
            <label className="flex items-center gap-2 text-sm text-slate-600">
              <input type="checkbox" className="rounded text-brand-600" checked={f.meus} onChange={(e) => setF({ ...f, meus: e.target.checked })} /> Somente meus
            </label>
          )}
        </div>
      </Card>
      {erro && <Alert>{erro}</Alert>}
      {carregando && !dados && <Carregando />}
      {dados?.length === 0 && <Card><Vazio acao={podeCriar && <ButtonLink to="/projetos/novo" variant="secondary">Cadastrar o primeiro projeto</ButtonLink>}>Nenhum projeto encontrado.</Vazio></Card>}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {dados?.map((p) => (
          <Link key={p.id} to={`/projetos/${p.id}`} className="group flex flex-col rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-brand-300 hover:shadow-md">
            <div className="flex items-start justify-between gap-2">
              <span className="rounded-lg bg-brand-50 px-2 py-1 text-xs font-semibold text-brand-700">{TIPOS[p.tipo]}</span>
              <Badge valor={p.status}>{p.status === 'ATIVO' ? 'Ativo' : 'Inativo'}</Badge>
            </div>
            <h3 className="mt-3 font-semibold text-slate-900 group-hover:text-brand-800">{p.nome}</h3>
            {p.descricao && <p className="mt-1 line-clamp-2 text-sm text-slate-500">{p.descricao}</p>}
            <div className="mt-auto grid grid-cols-2 gap-3 border-t border-slate-100 pt-4 text-xs text-slate-500">
              <span className="flex items-center gap-1.5"><Icone nome="mapa" className="h-4 w-4" />{p.localizacao}</span>
              <span className="text-right">{p.area_hectares ? `${numero(p.area_hectares)} ha` : '—'}</span>
              <span className="col-span-2 truncate">Proprietário: {p.proprietario.nome}</span>
            </div>
          </Link>
        ))}
      </div>
    </>
  )
}
