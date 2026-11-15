import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Alert, Button, Field } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import AuthLayout from '../layouts/AuthLayout'
import { authService, type DadosRegistro } from '../services'

export default function Registro() {
  const navigate = useNavigate()
  const { enviando, erro, executar } = useAcao()
  const [f, setF] = useState({ nome: '', cpf: '', email: '', senha: '', perfil: 'COMPRADOR' as DadosRegistro['perfil'], razao_social: '', cnpj: '' })
  const campo = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value })

  async function enviar(e: FormEvent) {
    e.preventDefault()
    const ok = await executar(() => authService.registrar({
      nome: f.nome, cpf: f.cpf.replace(/\D/g, ''), email: f.email, senha: f.senha, perfil: f.perfil,
      empresa: { razao_social: f.razao_social, cnpj: f.cnpj.replace(/\D/g, '') },
    }))
    if (ok) navigate('/login', { state: { mensagem: 'Cadastro realizado. A empresa fica PENDENTE até a aprovação do administrador.' } })
  }

  return (
    <AuthLayout titulo="Criar conta" subtitulo="Autocadastro de Vendedor ou Comprador. A empresa é criada como PENDENTE e precisa ser aprovada pelo administrador.">
      <form onSubmit={enviar} className="space-y-4">
        {erro && <Alert>{erro}</Alert>}
        <Field label="Nome completo"><input className="input" required minLength={2} value={f.nome} onChange={campo('nome')} /></Field>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="CPF" ajuda="Somente números"><input className="input" required value={f.cpf} onChange={campo('cpf')} inputMode="numeric" /></Field>
          <Field label="Perfil">
            <select className="input" value={f.perfil} onChange={campo('perfil')}>
              <option value="COMPRADOR">Comprador</option>
              <option value="VENDEDOR">Vendedor</option>
            </select>
          </Field>
        </div>
        <Field label="E-mail"><input className="input" type="email" required value={f.email} onChange={campo('email')} /></Field>
        <Field label="Senha" ajuda="Mínimo de 8 caracteres, com maiúscula, minúscula e número">
          <input className="input" type="password" required minLength={8} value={f.senha} onChange={campo('senha')} />
        </Field>
        <fieldset className="space-y-4 rounded-xl border border-slate-200 p-4">
          <legend className="px-1 text-xs font-semibold uppercase text-slate-500">Empresa</legend>
          <Field label="Razão social"><input className="input" required minLength={2} value={f.razao_social} onChange={campo('razao_social')} /></Field>
          <Field label="CNPJ" ajuda="Somente números"><input className="input" required value={f.cnpj} onChange={campo('cnpj')} inputMode="numeric" /></Field>
        </fieldset>
        <Button type="submit" className="w-full" disabled={enviando}>{enviando ? 'Enviando…' : 'Criar conta'}</Button>
        <p className="text-center text-sm text-slate-500">Já tem conta? <Link to="/login" className="font-medium text-brand-700">Entrar</Link></p>
      </form>
    </AuthLayout>
  )
}
