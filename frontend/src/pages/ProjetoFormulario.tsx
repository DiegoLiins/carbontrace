import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Field, PageHeader } from '../components/ui'
import { projetosService, type ProjetoDados } from '../services/projetos'
import { TIPOS } from '../utils/format'
import type { TipoProjeto } from '../types'

const VAZIO = { nome: '', descricao: '', tipo: 'REFLORESTAMENTO' as TipoProjeto, localizacao: '', metodologia: '', area_hectares: '' }

export default function ProjetoFormulario() {
  const { id } = useParams()
  const editando = id !== undefined
  const navigate = useNavigate()
  const [form, setForm] = useState(VAZIO)
  const [carregando, setCarregando] = useState(editando)
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  useEffect(() => {
    if (!editando) return
    projetosService.obter(Number(id))
      .then((p) => setForm({ nome: p.nome, descricao: p.descricao ?? '', tipo: p.tipo, localizacao: p.localizacao, metodologia: p.metodologia ?? '', area_hectares: p.area_hectares ?? '' }))
      .catch((e: Error) => setErro(e.message))
      .finally(() => setCarregando(false))
  }, [editando, id])

  async function salvar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setEnviando(true)
    const dados: ProjetoDados = { ...form, descricao: form.descricao || null, metodologia: form.metodologia || null, area_hectares: form.area_hectares || null }
    try {
      const p = editando ? await projetosService.atualizar(Number(id), dados) : await projetosService.criar(dados)
      navigate(`/projetos/${p.id}`)
    } catch (err) {
      setErro((err as Error).message)
    } finally {
      setEnviando(false)
    }
  }

  const set = (k: keyof typeof VAZIO) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => setForm({ ...form, [k]: e.target.value })

  return (
    <>
      <PageHeader titulo={editando ? 'Editar projeto' : 'Cadastrar projeto ambiental'}
        subtitulo="Informe os dados do projeto que dará origem aos créditos. Os créditos gerados só serão comercializados após validação de um auditor."
        voltar={editando ? { to: `/projetos/${id}`, label: 'Voltar ao projeto' } : { to: '/projetos', label: 'Projetos' }} />
      {carregando ? <Carregando /> : (
        <form onSubmit={salvar} className="grid gap-6 lg:grid-cols-3">
          <Card title="Identificação" className="lg:col-span-2">
            <div className="space-y-4">
              {erro && <Alert>{erro}</Alert>}
              <Field label="Nome do projeto"><input className="input" required minLength={3} maxLength={150} value={form.nome} onChange={set('nome')} /></Field>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Tipo">
                  <select className="input" value={form.tipo} onChange={set('tipo')}>
                    {Object.entries(TIPOS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  </select>
                </Field>
                <Field label="Metodologia" ajuda="Ex.: VM0047, VM0015 (REDD+)"><input className="input" maxLength={120} value={form.metodologia} onChange={set('metodologia')} /></Field>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Localização"><input className="input" required maxLength={150} placeholder="Município - UF" value={form.localizacao} onChange={set('localizacao')} /></Field>
                <Field label="Área (hectares)"><input className="input" type="number" step="0.01" min="0.01" value={form.area_hectares} onChange={set('area_hectares')} /></Field>
              </div>
              <Field label="Descrição"><textarea className="input" rows={5} maxLength={2000} value={form.descricao} onChange={set('descricao')} placeholder="Objetivo, atividades e benefícios ambientais do projeto" /></Field>
            </div>
          </Card>
          <div className="space-y-6">
            <Card title="Como funciona">
              <ol className="space-y-3 text-sm text-slate-600">
                {['Cadastre o projeto ambiental.', 'Registre a geração de créditos (tCO₂e) por ano de referência.', 'Um auditor valida cada crédito.', 'Créditos aprovados podem ser ofertados no marketplace.'].map((t, i) => (
                  <li key={t} className="flex gap-3"><span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-100 text-xs font-bold text-brand-700">{i + 1}</span>{t}</li>
                ))}
              </ol>
            </Card>
            <div className="flex gap-2">
              <Button variant="secondary" className="flex-1" onClick={() => navigate(-1)}>Cancelar</Button>
              <Button type="submit" className="flex-1" disabled={enviando}>{enviando ? 'Salvando…' : 'Salvar projeto'}</Button>
            </div>
          </div>
        </form>
      )}
    </>
  )
}
