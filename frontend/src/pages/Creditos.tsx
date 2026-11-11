import { useState, type FormEvent } from 'react'
import { Alert, Badge, Button, Card, Field, Modal, PageHeader, Vazio } from '../components/ui'
import { api, qs } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { dataHora, hashCurto, moeda, STATUS_CREDITO, toneladas } from '../utils/format'
import type { Credito, Projeto, StatusCredito, Validacao } from '../types'
import { useApi } from '../hooks/useApi'

type Acao = { tipo: 'gerar' } | { tipo: 'validar'; credito: Credito } | { tipo: 'ofertar'; credito: Credito } | { tipo: 'detalhe'; credito: Credito }

export default function Creditos() {
  const { usuario, tem } = useAuth()
  const [status, setStatus] = useState<StatusCredito | ''>(tem('AUDITOR') ? 'PENDENTE' : '')
  const [meus, setMeus] = useState(tem('VENDEDOR', 'COMPRADOR'))
  const { dados, erro, recarregar } = useApi<Credito[]>(`/creditos${qs({ status, meus: meus || undefined })}`)
  const [acao, setAcao] = useState<Acao | null>(null)
  const [msg, setMsg] = useState<string | null>(null)

  async function retirar(c: Credito) {
    await api.del(`/creditos/${c.id}/oferta`)
    recarregar()
  }

  function concluir(texto: string) {
    setAcao(null)
    setMsg(texto)
    recarregar()
  }

  return (
    <>
      <PageHeader titulo="Créditos de carbono" subtitulo="Geração, validação e oferta de créditos (1 crédito = lote de tCO₂e de um projeto)"
        acoes={tem('VENDEDOR', 'ADMIN') && <Button onClick={() => setAcao({ tipo: 'gerar' })}>+ Registrar geração</Button>} />
      {msg && <div className="mb-4"><Alert tipo="sucesso">{msg}</Alert></div>}
      <Card>
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <select className="input max-w-xs" value={status} onChange={(e) => setStatus(e.target.value as StatusCredito | '')}>
            <option value="">Todos os status</option>
            {Object.entries(STATUS_CREDITO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <label className="flex items-center gap-2 text-sm text-slate-600">
            <input type="checkbox" checked={meus} onChange={(e) => setMeus(e.target.checked)} /> Somente meus
          </label>
        </div>
        {erro && <Alert>{erro}</Alert>}
        {dados?.length === 0 ? <Vazio>Nenhum crédito encontrado.</Vazio> : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-100">
              <thead><tr><th className="th">Serial</th><th className="th">Projeto</th><th className="th">Ano</th><th className="th">Quantidade</th><th className="th">Status</th><th className="th">Proprietário</th><th className="th">Preço/t</th><th className="th" /></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {dados?.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50">
                    <td className="td"><button className="font-mono text-xs text-brand-700 hover:underline" onClick={() => setAcao({ tipo: 'detalhe', credito: c })}>{c.codigo_serial}</button></td>
                    <td className="td">{c.projeto.nome}</td>
                    <td className="td">{c.ano_referencia}</td>
                    <td className="td">{toneladas(c.toneladas_co2)}</td>
                    <td className="td"><Badge valor={c.status}>{STATUS_CREDITO[c.status]}</Badge>{c.a_venda && <span className="ml-1 text-xs text-sky-700">· à venda</span>}</td>
                    <td className="td">{c.proprietario.nome}</td>
                    <td className="td">{c.preco_tonelada ? moeda(c.preco_tonelada) : '—'}</td>
                    <td className="td whitespace-nowrap text-right">
                      {tem('AUDITOR') && c.status === 'PENDENTE' && <Button onClick={() => setAcao({ tipo: 'validar', credito: c })}>Validar</Button>}
                      {c.proprietario.id === usuario?.id && c.status === 'VALIDADO' && !c.a_venda && <Button onClick={() => setAcao({ tipo: 'ofertar', credito: c })}>Ofertar</Button>}
                      {c.proprietario.id === usuario?.id && c.status === 'VALIDADO' && c.a_venda && <Button variant="secondary" onClick={() => retirar(c)}>Retirar oferta</Button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {acao?.tipo === 'gerar' && <GerarModal onFechar={() => setAcao(null)} onOk={() => concluir('Geração de crédito registrada. Aguardando validação do auditor.')} />}
      {acao?.tipo === 'validar' && <ValidarModal credito={acao.credito} onFechar={() => setAcao(null)} onOk={() => concluir('Validação registrada.')} />}
      {acao?.tipo === 'ofertar' && <OfertarModal credito={acao.credito} onFechar={() => setAcao(null)} onOk={() => concluir('Crédito disponibilizado no mercado.')} />}
      {acao?.tipo === 'detalhe' && <DetalheModal credito={acao.credito} onFechar={() => setAcao(null)} />}
    </>
  )
}

function GerarModal({ onFechar, onOk }: { onFechar: () => void; onOk: () => void }) {
  const { tem } = useAuth()
  const { dados: projetos } = useApi<Projeto[]>(`/projetos${qs({ meus: tem('ADMIN') ? undefined : true, status: 'ATIVO' })}`)
  const [form, setForm] = useState({ projeto_id: '', ano_referencia: String(new Date().getFullYear()), toneladas_co2: '' })
  const [erro, setErro] = useState<string | null>(null)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    try {
      await api.post('/creditos', { projeto_id: Number(form.projeto_id), ano_referencia: Number(form.ano_referencia), toneladas_co2: form.toneladas_co2 })
      onOk()
    } catch (err) {
      setErro((err as Error).message)
    }
  }

  return (
    <Modal titulo="Registrar geração de créditos" aberto onFechar={onFechar}>
      <form onSubmit={enviar} className="space-y-3">
        {erro && <Alert>{erro}</Alert>}
        {projetos?.length === 0 && <Alert tipo="info">Cadastre um projeto ativo antes de registrar créditos.</Alert>}
        <Field label="Projeto">
          <select className="input" required value={form.projeto_id} onChange={(e) => setForm({ ...form, projeto_id: e.target.value })}>
            <option value="">Selecione…</option>
            {projetos?.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}
          </select>
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Ano de referência"><input className="input" type="number" min={2000} max={2100} required value={form.ano_referencia} onChange={(e) => setForm({ ...form, ano_referencia: e.target.value })} /></Field>
          <Field label="Toneladas de CO₂e"><input className="input" type="number" step="0.01" min="0.01" required value={form.toneladas_co2} onChange={(e) => setForm({ ...form, toneladas_co2: e.target.value })} /></Field>
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onFechar}>Cancelar</Button>
          <Button type="submit">Registrar</Button>
        </div>
      </form>
    </Modal>
  )
}

function ValidarModal({ credito, onFechar, onOk }: { credito: Credito; onFechar: () => void; onOk: () => void }) {
  const [parecer, setParecer] = useState('')
  const [erro, setErro] = useState<string | null>(null)

  async function decidir(resultado: 'APROVADO' | 'REJEITADO') {
    try {
      await api.post(`/creditos/${credito.id}/validar`, { resultado, parecer: parecer || null })
      onOk()
    } catch (err) {
      setErro((err as Error).message)
    }
  }

  return (
    <Modal titulo="Validar crédito" aberto onFechar={onFechar}>
      <div className="space-y-3 text-sm">
        {erro && <Alert>{erro}</Alert>}
        <p><strong>{credito.codigo_serial}</strong> — {credito.projeto.nome}</p>
        <p>{toneladas(credito.toneladas_co2)} · ano {credito.ano_referencia}</p>
        <Field label="Parecer técnico"><textarea className="input" rows={3} maxLength={1000} value={parecer} onChange={(e) => setParecer(e.target.value)} /></Field>
        <p className="text-xs text-slate-500">A validação é registrada de forma imutável e encadeada na cadeia de HASH.</p>
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="danger" onClick={() => decidir('REJEITADO')}>Rejeitar</Button>
          <Button onClick={() => decidir('APROVADO')}>Aprovar</Button>
        </div>
      </div>
    </Modal>
  )
}

function OfertarModal({ credito, onFechar, onOk }: { credito: Credito; onFechar: () => void; onOk: () => void }) {
  const [preco, setPreco] = useState('')
  const [erro, setErro] = useState<string | null>(null)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    try {
      await api.post(`/creditos/${credito.id}/oferta`, { preco_tonelada: preco })
      onOk()
    } catch (err) {
      setErro((err as Error).message)
    }
  }

  return (
    <Modal titulo="Ofertar crédito no mercado" aberto onFechar={onFechar}>
      <form onSubmit={enviar} className="space-y-3 text-sm">
        {erro && <Alert>{erro}</Alert>}
        <p><strong>{credito.codigo_serial}</strong> — {toneladas(credito.toneladas_co2)}</p>
        <Field label="Preço por tonelada (R$)"><input className="input" type="number" step="0.01" min="0.01" required value={preco} onChange={(e) => setPreco(e.target.value)} /></Field>
        {preco && <p className="text-slate-600">Valor total: <strong>{moeda(Number(preco) * Number(credito.toneladas_co2))}</strong></p>}
        <div className="flex justify-end gap-2 pt-2">
          <Button type="button" variant="secondary" onClick={onFechar}>Cancelar</Button>
          <Button type="submit">Ofertar</Button>
        </div>
      </form>
    </Modal>
  )
}

function DetalheModal({ credito, onFechar }: { credito: Credito; onFechar: () => void }) {
  const { dados: validacao } = useApi<Validacao>(credito.status === 'PENDENTE' ? null : `/creditos/${credito.id}/validacao`)
  return (
    <Modal titulo={`Crédito ${credito.codigo_serial}`} aberto onFechar={onFechar}>
      <dl className="space-y-2 text-sm">
        <div><dt className="label">Projeto</dt><dd>{credito.projeto.nome}</dd></div>
        <div className="grid grid-cols-3 gap-2">
          <div><dt className="label">Ano</dt><dd>{credito.ano_referencia}</dd></div>
          <div><dt className="label">Quantidade</dt><dd>{toneladas(credito.toneladas_co2)}</dd></div>
          <div><dt className="label">Status</dt><dd><Badge valor={credito.status}>{STATUS_CREDITO[credito.status]}</Badge></dd></div>
        </div>
        <div><dt className="label">Registrado em</dt><dd>{dataHora(credito.criado_em)}</dd></div>
        <div><dt className="label">HASH do registro (SHA-256)</dt><dd className="break-all font-mono text-xs">{credito.hash_registro}</dd></div>
        {validacao && (
          <div className="rounded-lg bg-slate-50 p-3">
            <dt className="label">Validação</dt>
            <dd><Badge valor={validacao.resultado} /> por {validacao.auditor.nome} em {dataHora(validacao.criado_em)}</dd>
            {validacao.parecer && <dd className="mt-1 text-slate-600">“{validacao.parecer}”</dd>}
            <dd className="mt-1 font-mono text-xs text-slate-500">HASH {hashCurto(validacao.hash_registro)}</dd>
          </div>
        )}
      </dl>
    </Modal>
  )
}
