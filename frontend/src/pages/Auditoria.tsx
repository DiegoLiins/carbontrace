import { useState, type FormEvent } from 'react'
import { Alert, Badge, Button, Card, Field, PageHeader, Vazio } from '../components/ui'
import { api } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { dataHora, hashCurto } from '../utils/format'
import type { Auditoria as A, EloCadeia, Verificacao } from '../types'
import { useApi } from '../hooks/useApi'

export default function Auditoria() {
  const { tem } = useAuth()
  const auditor = tem('AUDITOR', 'ADMIN')
  const historico = useApi<A[]>(auditor ? '/auditoria/hash' : null)
  const cadeia = useApi<EloCadeia[]>(auditor ? '/auditoria/cadeia?limite=20' : null)
  const [ultima, setUltima] = useState<A | null>(null)
  const [executando, setExecutando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  async function executar() {
    setExecutando(true)
    setErro(null)
    try {
      setUltima(await api.post<A>('/auditoria/hash'))
      historico.recarregar()
    } catch (e) {
      setErro((e as Error).message)
    } finally {
      setExecutando(false)
    }
  }

  return (
    <>
      <PageHeader titulo="Auditoria de integridade (HASH)"
        subtitulo="Cada crédito, validação e transação recebe um HASH SHA-256 encadeado ao registro anterior. A auditoria recalcula todos os HASHES em código e detecta qualquer adulteração."
        acoes={auditor && <Button onClick={executar} disabled={executando}>{executando ? 'Auditando…' : 'Executar auditoria completa'}</Button>} />
      {erro && <div className="mb-4"><Alert>{erro}</Alert></div>}
      {ultima && (
        <div className="mb-6">
          <Alert tipo={ultima.integro ? 'sucesso' : 'erro'}>
            <strong>{ultima.integro ? 'Base íntegra.' : 'Divergências detectadas!'}</strong>{' '}
            {ultima.registros_integros}/{ultima.total_registros} registros íntegros · {ultima.divergencias} divergência(s).
            {ultima.detalhes && ultima.detalhes.length > 0 && (
              <ul className="mt-2 list-disc pl-5">
                {ultima.detalhes.map((d, i) => <li key={i}>{d.entidade} #{d.entidade_id}: {d.motivo}</li>)}
              </ul>
            )}
          </Alert>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <VerificarRegistro />
        {auditor && (
          <Card title="Histórico de auditorias" className="lg:col-span-2">
            {historico.dados?.length === 0 ? <Vazio>Nenhuma auditoria executada.</Vazio> : (
              <table className="min-w-full divide-y divide-slate-100">
                <thead><tr><th className="th">Data</th><th className="th">Executor</th><th className="th">Registros</th><th className="th">Divergências</th><th className="th">Resultado</th></tr></thead>
                <tbody className="divide-y divide-slate-100">
                  {historico.dados?.map((a) => (
                    <tr key={a.id}>
                      <td className="td">{dataHora(a.criado_em)}</td>
                      <td className="td">{a.executor.nome}</td>
                      <td className="td">{a.registros_integros}/{a.total_registros}</td>
                      <td className="td">{a.divergencias}</td>
                      <td className="td"><Badge valor={a.integro ? 'INTEGRO' : 'DIVERGENTE'}>{a.integro ? 'Íntegro' : 'Divergente'}</Badge></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        )}
      </div>

      {auditor && (
        <Card title="Cadeia de HASH (últimos elos)" className="mt-6">
          {cadeia.dados?.length === 0 ? <Vazio>Cadeia vazia.</Vazio> : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-100">
                <thead><tr><th className="th">#</th><th className="th">Entidade</th><th className="th">HASH do registro</th><th className="th">HASH anterior</th><th className="th">HASH do elo</th><th className="th">Data</th></tr></thead>
                <tbody className="divide-y divide-slate-100 font-mono text-xs">
                  {cadeia.dados?.map((e) => (
                    <tr key={e.id}>
                      <td className="td">{e.id}</td>
                      <td className="td font-sans">{e.entidade} #{e.entidade_id}</td>
                      <td className="td" title={e.hash_registro}>{hashCurto(e.hash_registro)}</td>
                      <td className="td" title={e.hash_anterior}>{hashCurto(e.hash_anterior)}</td>
                      <td className="td" title={e.hash_atual}>{hashCurto(e.hash_atual)}</td>
                      <td className="td font-sans">{dataHora(e.criado_em)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}
    </>
  )
}

function VerificarRegistro() {
  const [entidade, setEntidade] = useState('CREDITO')
  const [id, setId] = useState('')
  const [res, setRes] = useState<Verificacao | null>(null)
  const [erro, setErro] = useState<string | null>(null)

  async function verificar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setRes(null)
    try {
      setRes(await api.get<Verificacao>(`/auditoria/verificar/${entidade}/${Number(id)}`))
    } catch (err) {
      setErro((err as Error).message)
    }
  }

  return (
    <Card title="Verificar um registro">
      <form onSubmit={verificar} className="space-y-3">
        <Field label="Tipo">
          <select className="input" value={entidade} onChange={(e) => setEntidade(e.target.value)}>
            <option value="CREDITO">Crédito</option>
            <option value="VALIDACAO">Validação</option>
            <option value="TRANSACAO">Transação</option>
          </select>
        </Field>
        <Field label="ID"><input className="input" type="number" min={1} required value={id} onChange={(e) => setId(e.target.value)} /></Field>
        <Button type="submit" className="w-full">Verificar</Button>
      </form>
      {erro && <div className="mt-3"><Alert>{erro}</Alert></div>}
      {res && (
        <div className="mt-4 space-y-2 text-xs">
          <Badge valor={res.integro ? 'INTEGRO' : 'DIVERGENTE'}>{res.integro ? 'Registro íntegro' : 'Registro adulterado'}</Badge>
          <p><span className="font-semibold">Armazenado:</span> <span className="break-all font-mono">{res.hash_armazenado}</span></p>
          <p><span className="font-semibold">Recalculado:</span> <span className="break-all font-mono">{res.hash_recalculado || '—'}</span></p>
          <p><span className="font-semibold">Encadeamento:</span> {res.encadeamento_ok ? 'OK' : 'Quebrado'}</p>
        </div>
      )}
    </Card>
  )
}
