import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Field, PageHeader } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { organizacoesService, projetosService } from '../services'
import { TIPOS_PROJETO } from '../utils/format'

const VAZIO = { nome: '', descricao: '', tipo: 'REFLORESTAMENTO', localizacao: '', area_hectares: '', data_inicio: '', data_termino_prevista: '', id_certificadora: '' }

export default function ProjetoFormulario() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { enviando, erro, executar } = useAcao()
  const [f, setF] = useState(VAZIO)
  const [mets, setMets] = useState<number[]>([])
  const opcoes = useApi('opcoes', async () => ({
    certificadoras: await organizacoesService.certificadoras(true), metodologias: await organizacoesService.metodologias(true),
  }))
  useEffect(() => {
    if (!id) return
    projetosService.obter(Number(id)).then((p) => {
      setF({ nome: p.nome, descricao: p.descricao ?? '', tipo: p.tipo ?? '', localizacao: p.localizacao ?? '', area_hectares: p.area_hectares ?? '',
        data_inicio: p.data_inicio ?? '', data_termino_prevista: p.data_termino_prevista ?? '', id_certificadora: String(p.id_certificadora ?? '') })
      setMets(p.metodologias.map((m) => m.id_metodologia))
    })
  }, [id])
  const campo = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })

  async function enviar(e: FormEvent) {
    e.preventDefault()
    const dados = {
      nome: f.nome, descricao: f.descricao || null, tipo: f.tipo || null, localizacao: f.localizacao || null,
      area_hectares: f.area_hectares || null, data_inicio: f.data_inicio || null, data_termino_prevista: f.data_termino_prevista || null,
      id_certificadora: f.id_certificadora ? Number(f.id_certificadora) : null, metodologias: mets,
    }
    const p = await executar(() => (id ? projetosService.atualizar(Number(id), dados) : projetosService.criar(dados)))
    if (p) navigate(`/projetos/${p.id_projeto}`)
  }

  return (
    <>
      <PageHeader titulo={id ? 'Editar projeto' : 'Novo projeto'} voltar={{ to: id ? `/projetos/${id}` : '/projetos', label: 'Voltar' }}
        subtitulo="O projeto é cadastrado em nome da sua empresa e começa Em análise. Envie para certificação quando estiver completo." />
      <Card>
        {opcoes.carregando ? <Carregando /> : (
          <form onSubmit={enviar} className="grid gap-4 sm:grid-cols-2">
            {erro && <div className="sm:col-span-2"><Alert>{erro}</Alert></div>}
            <Field label="Nome" className="sm:col-span-2"><input className="input" required minLength={3} value={f.nome} onChange={campo('nome')} /></Field>
            <Field label="Tipo">
              <select className="input" value={f.tipo} onChange={campo('tipo')}>
                {Object.entries(TIPOS_PROJETO).map(([v, r]) => <option key={v} value={v}>{r}</option>)}
              </select>
            </Field>
            <Field label="Localização"><input className="input" value={f.localizacao} onChange={campo('localizacao')} /></Field>
            <Field label="Área (hectares)"><input className="input" type="number" step="0.01" min="0" value={f.area_hectares} onChange={campo('area_hectares')} /></Field>
            <Field label="Certificadora responsável">
              <select className="input" value={f.id_certificadora} onChange={campo('id_certificadora')}>
                <option value="">Selecione…</option>
                {opcoes.dados?.certificadoras.map((c) => <option key={c.id_certificadora} value={c.id_certificadora}>{c.nome}</option>)}
              </select>
            </Field>
            <Field label="Início"><input className="input" type="date" value={f.data_inicio} onChange={campo('data_inicio')} /></Field>
            <Field label="Término previsto"><input className="input" type="date" value={f.data_termino_prevista} onChange={campo('data_termino_prevista')} /></Field>
            <Field label="Metodologias" className="sm:col-span-2">
              <div className="mt-1 flex flex-wrap gap-3">
                {opcoes.dados?.metodologias.map((m) => (
                  <label key={m.id_metodologia} className="flex items-center gap-2 text-sm">
                    <input type="checkbox" checked={mets.includes(m.id_metodologia)}
                      onChange={(e) => setMets(e.target.checked ? [...mets, m.id_metodologia] : mets.filter((x) => x !== m.id_metodologia))} />
                    {m.nome} v{m.versao}
                  </label>
                ))}
              </div>
            </Field>
            <Field label="Descrição" className="sm:col-span-2"><textarea className="input" rows={4} value={f.descricao} onChange={campo('descricao')} /></Field>
            <div className="sm:col-span-2"><Button type="submit" disabled={enviando}>{enviando ? 'Salvando…' : 'Salvar'}</Button></div>
          </form>
        )}
      </Card>
    </>
  )
}
