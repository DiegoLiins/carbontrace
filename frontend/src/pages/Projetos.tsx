import { useState, type FormEvent } from 'react'
import { Alert, Badge, Button, Card, Field, Modal, PageHeader, Vazio } from '../components/ui'
import { api, qs } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { numero, TIPOS } from '../utils/format'
import type { Projeto, TipoProjeto } from '../types'
import { useApi } from '../hooks/useApi'

const VAZIO = { nome: '', descricao: '', tipo: 'REFLORESTAMENTO' as TipoProjeto, localizacao: '', metodologia: '', area_hectares: '' }

export default function Projetos() {
  const { usuario, tem } = useAuth()
  const [filtros, setFiltros] = useState({ busca: '', tipo: '', meus: false })
  const { dados, erro, recarregar } = useApi<Projeto[]>(`/projetos${qs({ busca: filtros.busca, tipo: filtros.tipo, meus: filtros.meus || undefined })}`)
  const [editando, setEditando] = useState<Projeto | null>(null)
  const [aberto, setAberto] = useState(false)
  const [form, setForm] = useState(VAZIO)
  const [erroForm, setErroForm] = useState<string | null>(null)
  const podeCriar = tem('VENDEDOR', 'ADMIN')

  function abrir(p?: Projeto) {
    setEditando(p ?? null)
    setForm(p ? { nome: p.nome, descricao: p.descricao ?? '', tipo: p.tipo, localizacao: p.localizacao, metodologia: p.metodologia ?? '', area_hectares: p.area_hectares ?? '' } : VAZIO)
    setErroForm(null)
    setAberto(true)
  }

  async function salvar(e: FormEvent) {
    e.preventDefault()
    const corpo = { ...form, descricao: form.descricao || null, metodologia: form.metodologia || null, area_hectares: form.area_hectares || null }
    try {
      if (editando) await api.patch(`/projetos/${editando.id}`, corpo)
      else await api.post('/projetos', corpo)
      setAberto(false)
      recarregar()
    } catch (err) {
      setErroForm((err as Error).message)
    }
  }

  async function alternarStatus(p: Projeto) {
    if (p.status === 'ATIVO') await api.del(`/projetos/${p.id}`)
    else await api.patch(`/projetos/${p.id}`, { status: 'ATIVO' })
    recarregar()
  }

  const podeEditar = (p: Projeto) => tem('ADMIN') || p.proprietario.id === usuario?.id

  return (
    <>
      <PageHeader titulo="Projetos" subtitulo="Projetos que contribuem para a redução de emissões de carbono"
        acoes={podeCriar && <Button onClick={() => abrir()}>+ Novo projeto</Button>} />
      <Card>
        <div className="mb-4 flex flex-wrap gap-3">
          <input className="input max-w-xs" placeholder="Buscar por nome…" value={filtros.busca} onChange={(e) => setFiltros({ ...filtros, busca: e.target.value })} />
          <select className="input max-w-xs" value={filtros.tipo} onChange={(e) => setFiltros({ ...filtros, tipo: e.target.value })}>
            <option value="">Todos os tipos</option>
            {Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          {podeCriar && (
            <label className="flex items-center gap-2 text-sm text-slate-600">
              <input type="checkbox" checked={filtros.meus} onChange={(e) => setFiltros({ ...filtros, meus: e.target.checked })} /> Somente meus
            </label>
          )}
        </div>
        {erro && <Alert>{erro}</Alert>}
        {dados && dados.length === 0 && <Vazio>Nenhum projeto encontrado.</Vazio>}
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {dados?.map((p) => (
            <article key={p.id} className="flex flex-col rounded-xl border border-slate-200 p-4">
              <div className="flex items-start justify-between gap-2">
                <h3 className="font-semibold text-slate-800">{p.nome}</h3>
                <Badge valor={p.status} />
              </div>
              <p className="mt-1 text-xs font-medium text-brand-700">{TIPOS[p.tipo]}</p>
              {p.descricao && <p className="mt-2 line-clamp-3 text-sm text-slate-600">{p.descricao}</p>}
              <dl className="mt-3 grid grid-cols-2 gap-2 text-xs text-slate-500">
                <div><dt className="font-semibold">Local</dt><dd>{p.localizacao}</dd></div>
                <div><dt className="font-semibold">Área</dt><dd>{p.area_hectares ? `${numero(p.area_hectares)} ha` : '—'}</dd></div>
                <div><dt className="font-semibold">Metodologia</dt><dd>{p.metodologia ?? '—'}</dd></div>
                <div><dt className="font-semibold">Proprietário</dt><dd>{p.proprietario.nome}</dd></div>
              </dl>
              {podeEditar(p) && (
                <div className="mt-4 flex gap-2 border-t border-slate-100 pt-3">
                  <Button variant="secondary" onClick={() => abrir(p)}>Editar</Button>
                  <Button variant="ghost" onClick={() => alternarStatus(p)}>{p.status === 'ATIVO' ? 'Inativar' : 'Reativar'}</Button>
                </div>
              )}
            </article>
          ))}
        </div>
      </Card>

      <Modal titulo={editando ? 'Editar projeto' : 'Novo projeto'} aberto={aberto} onFechar={() => setAberto(false)}>
        <form onSubmit={salvar} className="space-y-3">
          {erroForm && <Alert>{erroForm}</Alert>}
          <Field label="Nome"><input className="input" required minLength={3} value={form.nome} onChange={(e) => setForm({ ...form, nome: e.target.value })} /></Field>
          <Field label="Tipo">
            <select className="input" value={form.tipo} onChange={(e) => setForm({ ...form, tipo: e.target.value as TipoProjeto })}>
              {Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Localização"><input className="input" required value={form.localizacao} onChange={(e) => setForm({ ...form, localizacao: e.target.value })} /></Field>
            <Field label="Área (ha)"><input className="input" type="number" step="0.01" min="0.01" value={form.area_hectares} onChange={(e) => setForm({ ...form, area_hectares: e.target.value })} /></Field>
          </div>
          <Field label="Metodologia"><input className="input" placeholder="Ex.: VM0047" value={form.metodologia} onChange={(e) => setForm({ ...form, metodologia: e.target.value })} /></Field>
          <Field label="Descrição"><textarea className="input" rows={3} value={form.descricao} onChange={(e) => setForm({ ...form, descricao: e.target.value })} /></Field>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setAberto(false)}>Cancelar</Button>
            <Button type="submit">Salvar</Button>
          </div>
        </form>
      </Modal>
    </>
  )
}
