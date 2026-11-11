import { useState, type FormEvent } from 'react'
import { Alert, Badge, Button, Card, Carregando, Field, Icone, Modal, PageHeader, Stat, Tabela, Vazio } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { usuariosService, type UsuarioCriacao } from '../services/usuarios'
import { data, PERFIS } from '../utils/format'
import type { Perfil, Usuario } from '../types'

const VAZIO: UsuarioCriacao = { nome: '', email: '', senha: '', perfil: 'AUDITOR' }

export default function Usuarios() {
  const { usuario: eu } = useAuth()
  const { dados, erro, carregando, recarregar } = useApi('usuarios', () => usuariosService.listar())
  const [busca, setBusca] = useState('')
  const [perfil, setPerfil] = useState<Perfil | ''>('')
  const [aberto, setAberto] = useState(false)
  const [form, setForm] = useState(VAZIO)
  const [erroForm, setErroForm] = useState<string | null>(null)
  const [erroAcao, setErroAcao] = useState<string | null>(null)

  const termo = busca.toLowerCase()
  const lista = (dados ?? []).filter((u) => (!perfil || u.perfil === perfil) && (!termo || u.nome.toLowerCase().includes(termo) || u.email.toLowerCase().includes(termo)))
  const contar = (p: Perfil) => dados?.filter((u) => u.perfil === p).length ?? 0

  async function criar(e: FormEvent) {
    e.preventDefault()
    try {
      await usuariosService.criar(form)
      setAberto(false)
      setForm(VAZIO)
      recarregar()
    } catch (err) {
      setErroForm((err as Error).message)
    }
  }

  async function atualizar(u: Usuario, dadosNovos: Partial<Pick<Usuario, 'perfil' | 'ativo'>>) {
    setErroAcao(null)
    try {
      await usuariosService.atualizar(u.id, dadosNovos)
      recarregar()
    } catch (err) {
      setErroAcao((err as Error).message)
    }
  }

  return (
    <>
      <PageHeader titulo="Gerenciamento de usuários" subtitulo="Criação de contas, definição de perfis e desativação de acesso."
        acoes={<Button onClick={() => { setErroForm(null); setAberto(true) }}><Icone nome="mais" className="h-4 w-4" />Novo usuário</Button>} />
      <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Administradores" valor={contar('ADMIN')} icone="usuarios" tom="violeta" />
        <Stat label="Vendedores" valor={contar('VENDEDOR')} icone="folha" />
        <Stat label="Compradores" valor={contar('COMPRADOR')} icone="loja" tom="azul" />
        <Stat label="Auditores" valor={contar('AUDITOR')} icone="escudo" tom="ambar" />
      </div>
      {(erro || erroAcao) && <div className="mb-4"><Alert>{erro ?? erroAcao}</Alert></div>}
      <Card>
        <div className="mb-4 flex flex-wrap gap-3">
          <div className="relative w-full sm:w-72">
            <Icone nome="busca" className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input className="input pl-9" placeholder="Nome ou e-mail…" value={busca} onChange={(e) => setBusca(e.target.value)} />
          </div>
          <select className="input w-full sm:w-48" value={perfil} onChange={(e) => setPerfil(e.target.value as Perfil | '')} aria-label="Perfil">
            <option value="">Todos os perfis</option>
            {Object.entries(PERFIS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
        </div>
        {carregando && !dados ? <Carregando /> : lista.length === 0 ? <Vazio icone="usuarios">Nenhum usuário encontrado.</Vazio> : (
          <Tabela colunas={['Nome', 'E-mail', 'Perfil', 'Situação', 'Criado em', '']}>
            {lista.map((u) => (
              <tr key={u.id} className="hover:bg-slate-50">
                <td className="td pl-5 font-medium text-slate-800">{u.nome}{u.id === eu?.id && <span className="ml-2 text-xs text-slate-400">(você)</span>}</td>
                <td className="td">{u.email}</td>
                <td className="td">
                  <select className="input w-40 py-1" value={u.perfil} disabled={u.id === eu?.id} onChange={(e) => atualizar(u, { perfil: e.target.value as Perfil })} aria-label={`Perfil de ${u.nome}`}>
                    {Object.entries(PERFIS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  </select>
                </td>
                <td className="td"><Badge valor={u.ativo ? 'ATIVO' : 'INATIVO'}>{u.ativo ? 'Ativo' : 'Inativo'}</Badge></td>
                <td className="td">{data(u.criado_em)}</td>
                <td className="td pr-5 text-right">
                  {u.id !== eu?.id && <Button variant={u.ativo ? 'ghost' : 'secondary'} onClick={() => atualizar(u, { ativo: !u.ativo })}>{u.ativo ? 'Desativar' : 'Ativar'}</Button>}
                </td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
      <Modal titulo="Novo usuário" aberto={aberto} onFechar={() => setAberto(false)}>
        <form onSubmit={criar} className="space-y-4">
          {erroForm && <Alert>{erroForm}</Alert>}
          <Field label="Nome"><input className="input" required minLength={2} maxLength={120} value={form.nome} onChange={(e) => setForm({ ...form, nome: e.target.value })} /></Field>
          <Field label="E-mail"><input className="input" type="email" required maxLength={160} value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
          <Field label="Senha inicial" ajuda="Mínimo de 8 caracteres, com maiúsculas, minúsculas e números."><input className="input" type="password" required minLength={8} value={form.senha} onChange={(e) => setForm({ ...form, senha: e.target.value })} /></Field>
          <Field label="Perfil">
            <select className="input" value={form.perfil} onChange={(e) => setForm({ ...form, perfil: e.target.value as Perfil })}>
              {Object.entries(PERFIS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </Field>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" onClick={() => setAberto(false)}>Cancelar</Button>
            <Button type="submit">Criar usuário</Button>
          </div>
        </form>
      </Modal>
    </>
  )
}
