import { useState, type ChangeEvent, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Alert, Button, Field } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import AuthLayout from '../layouts/AuthLayout'
import { authService } from '../services/auth'

const PERFIS_AUTOCADASTRO = [
  { valor: 'COMPRADOR' as const, titulo: 'Comprador', texto: 'Adquire créditos para compensar emissões.' },
  { valor: 'VENDEDOR' as const, titulo: 'Vendedor', texto: 'Cadastra projetos e comercializa créditos.' },
]

export default function Registro() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ nome: '', email: '', senha: '', perfil: 'COMPRADOR' as 'COMPRADOR' | 'VENDEDOR' })
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setEnviando(true)
    try {
      await authService.registrar(form)
      await login(form.email, form.senha)
      navigate('/')
    } catch (err) {
      setErro((err as Error).message)
    } finally {
      setEnviando(false)
    }
  }

  const set = (k: 'nome' | 'email' | 'senha') => (e: ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value })

  return (
    <AuthLayout titulo="Criar conta" subtitulo="Perfis de Auditor e Administrador são criados apenas por um administrador.">
      <form onSubmit={enviar} className="space-y-4">
        {erro && <Alert>{erro}</Alert>}
        <fieldset>
          <legend className="label">Perfil</legend>
          <div className="grid gap-2 sm:grid-cols-2">
            {PERFIS_AUTOCADASTRO.map((p) => (
              <label key={p.valor} className={`cursor-pointer rounded-xl border p-3 text-sm transition ${form.perfil === p.valor ? 'border-brand-500 bg-brand-50 ring-2 ring-brand-200' : 'border-slate-200 bg-white hover:border-slate-300'}`}>
                <input type="radio" name="perfil" className="sr-only" checked={form.perfil === p.valor} onChange={() => setForm({ ...form, perfil: p.valor })} />
                <span className="block font-semibold text-slate-800">{p.titulo}</span>
                <span className="block text-xs text-slate-500">{p.texto}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <Field label="Nome ou razão social"><input className="input" required minLength={2} maxLength={120} value={form.nome} onChange={set('nome')} /></Field>
        <Field label="E-mail"><input className="input" type="email" required maxLength={160} autoComplete="email" value={form.email} onChange={set('email')} /></Field>
        <Field label="Senha" ajuda="Mínimo de 8 caracteres, com letras maiúsculas, minúsculas e números.">
          <input className="input" type="password" required minLength={8} autoComplete="new-password" value={form.senha} onChange={set('senha')} />
        </Field>
        <Button type="submit" className="w-full py-2.5" disabled={enviando}>{enviando ? 'Cadastrando…' : 'Criar conta'}</Button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-500">
        Já tem conta? <Link to="/login" className="font-semibold text-brand-700 hover:underline">Entrar</Link>
      </p>
    </AuthLayout>
  )
}
