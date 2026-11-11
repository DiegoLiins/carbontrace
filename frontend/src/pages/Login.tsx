import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { Alert, Button, Field } from '../components/ui'
import { useAuth } from '../hooks/useAuth'

export function AuthShell({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-brand-900 via-brand-800 to-emerald-600 p-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-8 shadow-2xl">
        <div className="mb-6 flex items-center gap-3">
          <img src="/favicon.svg" alt="" className="h-10 w-10" />
          <div>
            <p className="text-xl font-bold text-slate-800">CarbonTrace</p>
            <p className="text-xs text-slate-500">Rastreabilidade de créditos de carbono</p>
          </div>
        </div>
        <h1 className="mb-4 text-lg font-semibold text-slate-700">{titulo}</h1>
        {children}
      </div>
    </div>
  )
}

export default function Login() {
  const { usuario, login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  if (usuario) return <Navigate to="/" replace />

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setEnviando(true)
    try {
      await login(email, senha)
      navigate('/')
    } catch (err) {
      setErro((err as Error).message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <AuthShell titulo="Entrar">
      <form onSubmit={enviar} className="space-y-4">
        {erro && <Alert>{erro}</Alert>}
        <Field label="E-mail">
          <input className="input" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label="Senha">
          <input className="input" type="password" required autoComplete="current-password" value={senha} onChange={(e) => setSenha(e.target.value)} />
        </Field>
        <Button type="submit" className="w-full" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</Button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-500">
        Não tem conta? <Link to="/registrar" className="font-semibold text-brand-700 hover:underline">Cadastre-se</Link>
      </p>
    </AuthShell>
  )
}
