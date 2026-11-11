import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Badge, Button, Card, Carregando, Field, Hash, Icone, PageHeader, Vazio } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { auditoriaService } from '../services/auditoria'
import { dataHora, ENTIDADES } from '../utils/format'
import type { EntidadeAuditavel, Verificacao } from '../types'

const CORES_ENTIDADE: Record<string, string> = { CREDITO: 'bg-emerald-500', VALIDACAO: 'bg-amber-500', TRANSACAO: 'bg-sky-500' }

function linkEntidade(entidade: string, id: number) {
  return entidade === 'CREDITO' ? `/creditos/${id}` : null
}

export default function Integridade() {
  const [limite, setLimite] = useState(30)
  const cadeia = useApi(`cadeia-${limite}`, () => auditoriaService.cadeia(limite))

  return (
    <>
      <PageHeader titulo="Histórico de integridade" subtitulo="Cadeia de HASH dos registros protegidos. Cada elo combina o HASH do registro com o HASH do elo anterior: alterar qualquer registro quebra a cadeia a partir dele." />
      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Cadeia de HASH" subtitle="Elos mais recentes primeiro" className="lg:col-span-2"
          actions={
            <select className="input w-32 py-1" value={limite} onChange={(e) => setLimite(Number(e.target.value))} aria-label="Quantidade de elos">
              {[30, 100, 300].map((n) => <option key={n} value={n}>{n} elos</option>)}
            </select>
          }>
          {cadeia.erro && <Alert>{cadeia.erro}</Alert>}
          {cadeia.carregando && !cadeia.dados ? <Carregando /> : cadeia.dados?.length === 0 ? <Vazio icone="cadeia">A cadeia ainda está vazia.</Vazio> : (
            <ol className="relative">
              {cadeia.dados?.map((e, i, todos) => {
                const link = linkEntidade(e.entidade, e.entidade_id)
                return (
                  <li key={e.id} className="relative flex gap-4 pb-5">
                    {i < todos.length - 1 && <span className="absolute left-[15px] top-8 h-full w-0.5 bg-slate-200" />}
                    <span className={`relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-bold text-white ${CORES_ENTIDADE[e.entidade] ?? 'bg-slate-400'}`}>{e.id}</span>
                    <div className="min-w-0 flex-1 rounded-xl border border-slate-200 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="text-sm font-semibold text-slate-800">
                          {ENTIDADES[e.entidade] ?? e.entidade}{' '}
                          {link ? <Link to={link} className="text-brand-700 hover:underline">#{e.entidade_id}</Link> : `#${e.entidade_id}`}
                        </p>
                        <span className="text-xs text-slate-500">{dataHora(e.criado_em)}</span>
                      </div>
                      <div className="mt-2 grid gap-1.5 text-xs text-slate-500 sm:grid-cols-3">
                        <div className="min-w-0"><p className="label">Registro</p><Hash valor={e.hash_registro} /></div>
                        <div className="min-w-0"><p className="label">Elo anterior</p><Hash valor={e.hash_anterior} /></div>
                        <div className="min-w-0"><p className="label">Elo atual</p><Hash valor={e.hash_atual} /></div>
                      </div>
                    </div>
                  </li>
                )
              })}
            </ol>
          )}
        </Card>
        <div className="space-y-6">
          <VerificarRegistro />
          <Card title="Legenda">
            <ul className="space-y-2 text-sm text-slate-600">
              {Object.entries(ENTIDADES).map(([k, v]) => (
                <li key={k} className="flex items-center gap-2"><span className={`h-3 w-3 rounded-full ${CORES_ENTIDADE[k]}`} />{v}</li>
              ))}
            </ul>
            <p className="mt-4 text-xs text-amber-700">Padrão de HASH provisório (SHA-256 encadeado). Algoritmo, campos e formato serão definidos com o responsável pelo banco de dados.</p>
          </Card>
        </div>
      </div>
    </>
  )
}

function VerificarRegistro() {
  const [entidade, setEntidade] = useState<EntidadeAuditavel>('CREDITO')
  const [id, setId] = useState('')
  const [res, setRes] = useState<Verificacao | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  async function verificar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setRes(null)
    try {
      setRes(await auditoriaService.verificar(entidade, Number(id)))
    } catch (err) {
      setErro((err as Error).message)
    }
  }

  return (
    <Card title="Verificar um registro" subtitle="Recalcula o HASH de um registro específico">
      <form onSubmit={verificar} className="space-y-3">
        <Field label="Tipo de registro">
          <select className="input" value={entidade} onChange={(e) => setEntidade(e.target.value as EntidadeAuditavel)}>
            {Object.entries(ENTIDADES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </Field>
        <Field label="ID"><input className="input" type="number" min={1} required value={id} onChange={(e) => setId(e.target.value)} /></Field>
        <Button type="submit" className="w-full"><Icone nome="escudo" className="h-4 w-4" />Verificar</Button>
      </form>
      {erro && <div className="mt-3"><Alert>{erro}</Alert></div>}
      {res && (
        <div className="mt-4 space-y-2 text-xs">
          <Badge valor={res.integro ? 'INTEGRO' : 'DIVERGENTE'}>{res.integro ? 'Registro íntegro' : 'Registro divergente'}</Badge>
          <div><p className="label">Armazenado</p><Hash valor={res.hash_armazenado} completo /></div>
          <div><p className="label">Recalculado</p>{res.hash_recalculado ? <Hash valor={res.hash_recalculado} completo /> : '—'}</div>
          <p>Encadeamento: <strong>{res.encadeamento_ok ? 'OK' : 'quebrado'}</strong></p>
        </div>
      )}
    </Card>
  )
}
