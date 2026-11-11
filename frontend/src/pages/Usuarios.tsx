import { useState, type FormEvent } from 'react'
import { Alert, Badge, Button, Card, Field, Modal, PageHeader } from '../components/ui'
import { api } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { dataHora, PERFIS } from '../utils/format'
import type { Perfil, Usuario } from '../types'
import { useApi } from '../hooks/useApi'

export default function Usuarios() {
  const { usuario: eu } = useAuth()
  const { dados, erro, recarregar } = useApi<Usuario[]>('/usuarios')
  const [aberto, setAberto] = useState(false)
  const [form, setForm] = useState({ nome: '', email: '', senha: '', perfil: 'AUDITOR' as Perfil })
  const [erroForm, setErroForm] = useState<string | null>(null)
  const [erroAcao, setErroAcao] = useState<string | null>(null)

  async function criar(e: FormEvent) {
    e.preventDefault()
    try {
      await api.post('/usuarios', form)
      setAberto(false)
      setForm({ nome: '', email: '', senha: '', perfil: 'AUDITOR' })
      recarregar()
    } catch (err) {
      setErroForm((err as Error).message)
    }
  }

  async function atualizar(u: Usuario, dadosNovos: Partial<Usuario>) {
    setErroAcao(null)
    try {
      await api.patch(`/usuarios/${u.id}`, dadosNovos)
      recarregar()
    } catch (err) {
      setErroAcao((err as Error).message)
    }
  }

  return (
    <>
      <PageHeader titulo="Usuários" subtitulo="Gestão de usuários e perfis de acesso" acoes={<Button onClick={() => { setErroForm(null); setAberto(true) }}>+ Novo usuário</Button>} />
      {(erro || erroAcao) && <div className="mb-4"><Alert>{erro ?? erroAcao}</Alert></div>}
      <Card>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-100">
            <thead><tr><th className="th">Nome</th><th className="th">E-mail</th><th className="th">Perfil</th><th className="th">Situação</th><th className="th">Criado em</th><th className="th" /></tr></thead>
            <tbody className="divide-y divide-slate-100">
              {dados?.map((u) => (
                <tr key={u.id}>
                  <td className="td font-medium">{u.nome}</td>
                  <td className="td">{u.email}</td>
                  <td className="td">
                    <select className="input w-40 py-1" value={u.perfil} disabled={u.id === eu?.id} onChange={(e) => atualizar(u, { perfil: e.target.value as Perfil })}>
                      {Object.entries(PERFIS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                    </select>
                  </td>
                  <td className="td"><Badge valor={u.ativo ? 'ATIVO' : 'INATIVO'}>{u.ativo ? 'Ativo' : 'Inativo'}</Badge></td>
                  <td className="td">{dataHora(u.criado_em)}</td>
                  <td className="td text-right">
                    {u.id !== eu?.id && <Button variant="ghost" onClick={() => atualizar(u, { ativo: !u.ativo })}>{u.ativo ? 'Desativar' : 'Ativar'}</Button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
      <Modal titulo="Novo usuário" aberto={aberto} onFechar={() => setAberto(false)}>
        <form onSubmit={criar} className="space-y-3">
          {erroForm && <Alert>{erroForm}</Alert>}
          <Field label="Nome"><input className="input" required minLength={2} value={form.nome} onChange={(e) => setForm({ ...form, nome: e.target.value })} /></Field>
          <Field label="E-mail"><input className="input" type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
          <Field label="Senha inicial"><input className="input" type="password" required minLength={8} value={form.senha} onChange={(e) => setForm({ ...form, senha: e.target.value })} /></Field>
          <Field label="Perfil">
            <select className="input" value={form.perfil} onChange={(e) => setForm({ ...form, perfil: e.target.value as Perfil })}>
              {Object.entries(PERFIS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </Field>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setAberto(false)}>Cancelar</Button>
            <Button type="submit">Criar</Button>
          </div>
        </form>
      </Modal>
    </>
  )
}
