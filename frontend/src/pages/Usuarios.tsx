import { useState, type FormEvent } from 'react'
import { Alert, Badge, Button, Card, Carregando, Field, Modal, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { organizacoesService, usuariosService } from '../services'
import type { Perfil } from '../types'
import { PERFIS } from '../utils/format'

const NOVO = { nome: '', cpf: '', email: '', senha: '', perfil: 'AUDITOR' as Perfil, id_empresa: '', id_certificadora: '' }

export default function Usuarios() {
  const lista = useApi('usuarios', () => usuariosService.listar())
  const opcoes = useApi('opcoes', async () => ({ empresas: await organizacoesService.empresas(), certificadoras: await organizacoesService.certificadoras() }))
  const acao = useAcao()
  const [busca, setBusca] = useState('')
  const [aberto, setAberto] = useState(false)
  const [f, setF] = useState(NOVO)
  const campo = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })

  async function criar(e: FormEvent) {
    e.preventDefault()
    const ok = await acao.executar(() => usuariosService.criar({
      nome: f.nome, cpf: f.cpf.replace(/\D/g, ''), email: f.email, senha: f.senha, perfil: f.perfil,
      id_empresa: f.id_empresa ? Number(f.id_empresa) : null, id_certificadora: f.id_certificadora ? Number(f.id_certificadora) : null,
    }))
    if (ok) { setAberto(false); setF(NOVO); lista.recarregar() }
  }

  const filtrados = (lista.dados ?? []).filter((u) => `${u.nome} ${u.email}`.toLowerCase().includes(busca.toLowerCase()))
  return (
    <>
      <PageHeader titulo="Usuários" subtitulo="Vendedores e compradores pertencem a uma empresa; usuários certificadores, a uma certificadora."
        acoes={<Button onClick={() => { setAberto(true); acao.setErro(null) }}>Novo usuário</Button>} />
      <Card>
        <input className="input mb-4 max-w-xs" placeholder="Buscar por nome ou e-mail" value={busca} onChange={(e) => setBusca(e.target.value)} />
        {acao.erro && !aberto && <Alert>{acao.erro}</Alert>}
        {lista.carregando ? <Carregando /> : !filtrados.length ? <Vazio>Nenhum usuário.</Vazio> : (
          <Tabela colunas={['Nome', 'E-mail', 'Perfil', 'Vínculo', 'Situação', '']}>
            {filtrados.map((u) => (
              <tr key={u.id_usuario}>
                <td className="td pl-5 font-medium">{u.nome}</td>
                <td className="td">{u.email}</td>
                <td className="td"><Badge valor={u.perfil}>{PERFIS[u.perfil]}</Badge></td>
                <td className="td text-sm">{u.empresa?.razao_social ?? u.certificadora?.nome ?? '—'}</td>
                <td className="td"><StatusBadge valor={u.ativo ? 'ATIVO' : 'INATIVO'} /></td>
                <td className="td pr-5"><Button variant="ghost" onClick={async () => {
                  if (await acao.executar(() => usuariosService.atualizar(u.id_usuario, { ativo: !u.ativo }))) lista.recarregar()
                }}>{u.ativo ? 'Desativar' : 'Ativar'}</Button></td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
      <Modal aberto={aberto} onFechar={() => setAberto(false)} titulo="Novo usuário">
        <form onSubmit={criar} className="grid gap-4 sm:grid-cols-2">
          {acao.erro && <div className="sm:col-span-2"><Alert>{acao.erro}</Alert></div>}
          <Field label="Nome" className="sm:col-span-2"><input className="input" required value={f.nome} onChange={campo('nome')} /></Field>
          <Field label="CPF"><input className="input" required value={f.cpf} onChange={campo('cpf')} /></Field>
          <Field label="Perfil">
            <select className="input" value={f.perfil} onChange={campo('perfil')}>
              {Object.entries(PERFIS).map(([v, r]) => <option key={v} value={v}>{r}</option>)}
            </select>
          </Field>
          <Field label="E-mail"><input className="input" type="email" required value={f.email} onChange={campo('email')} /></Field>
          <Field label="Senha inicial"><input className="input" type="password" required minLength={8} value={f.senha} onChange={campo('senha')} /></Field>
          {(f.perfil === 'VENDEDOR' || f.perfil === 'COMPRADOR') && (
            <Field label="Empresa" className="sm:col-span-2">
              <select className="input" required value={f.id_empresa} onChange={campo('id_empresa')}>
                <option value="">Selecione…</option>
                {opcoes.dados?.empresas.map((e) => <option key={e.id_empresa} value={e.id_empresa}>{e.razao_social}</option>)}
              </select>
            </Field>
          )}
          {f.perfil === 'CERTIFICADORA' && (
            <Field label="Certificadora" className="sm:col-span-2">
              <select className="input" required value={f.id_certificadora} onChange={campo('id_certificadora')}>
                <option value="">Selecione…</option>
                {opcoes.dados?.certificadoras.map((c) => <option key={c.id_certificadora} value={c.id_certificadora}>{c.nome}</option>)}
              </select>
            </Field>
          )}
          <div className="sm:col-span-2"><Button type="submit" disabled={acao.enviando}>Criar</Button></div>
        </form>
      </Modal>
    </>
  )
}
