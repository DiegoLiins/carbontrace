import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Alert, Button, Field } from '../components/ui'
import { api } from '../services/api'
import { useAuth } from '../hooks/useAuth'
import { AuthShell } from './Login'

export default function Registro() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ nome: '', email: '', senha: '', perfil: 'COMPRADOR' })
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setEnviando(true)
    try {
      await api.post('/auth/registrar', form)
      await login(form.email, form.senha)
      navigate('/')
    } catch (err) {
      setErro((err as Error).message)
    } finally {
      setEnviando(false)
    }
  }

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm({ ...form, [k]: e.target.value })

  return (
    <AuthShell titulo="Criar conta">
      <form onSubmit={enviar} className="space-y-4">
        {erro && <Alert>{erro}</Alert>}
        <Field label="Nome"><input className="input" required minLength={2} value={form.nome} onChange={set('nome')} /></Field>
        <Field label="E-mail"><input className="input" type="email" required value={form.email} onChange={set('email')} /></Field>
        <Field label="Senha">
          <input className="input" type="password" required minLength={8} value={form.senha} onChange={set('senha')} />
          <span className="mt-1 block text-xs text-slate-400">Mínimo 8 caracteres, com maiúsculas, minúsculas e números.</span>
        </Field>
        <Field label="Perfil">
          <select className="input" value={form.perfil} onChange={set('perfil')}>
            <option value="COMPRADOR">Comprador — adquire créditos</option>
            <option value="VENDEDOR">Vendedor — cadastra projetos e vende créditos</option>
          </select>
        </Field>
        <Button type="submit" className="w-full" disabled={enviando}>{enviando ? 'Cadastrando…' : 'Cadastrar'}</Button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-500">
        Já tem conta? <Link to="/login" className="font-semibold text-brand-700 hover:underline">Entrar</Link>
      </p>
    </AuthShell>
  )
}
