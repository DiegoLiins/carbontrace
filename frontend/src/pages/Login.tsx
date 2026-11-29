import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Alert, Badge, Button, Field } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import AuthLayout from '../layouts/AuthLayout'
import { CONTAS_DEMONSTRACAO, MODO_DEMONSTRACAO } from '../utils/ambiente'

export default function Login() {
  const { usuario, login } = useAuth()
  const navigate = useNavigate()
  const mensagem = (useLocation().state as { mensagem?: string } | null)?.mensagem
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
    <AuthLayout titulo="Entrar na plataforma" subtitulo="Acesse com o e-mail e a senha cadastrados.">
      <form onSubmit={enviar} className="space-y-4">
        {mensagem && <Alert tipo="sucesso">{mensagem}</Alert>}
        {erro && <Alert>{erro}</Alert>}
        <Field label="E-mail">
          <input className="input" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label="Senha">
          <input className="input" type="password" required autoComplete="current-password" value={senha} onChange={(e) => setSenha(e.target.value)} />
        </Field>
        <Button type="submit" className="w-full py-2.5" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</Button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-500">
        Não tem conta? <Link to="/registrar" className="font-semibold text-brand-700 hover:underline">Cadastre-se</Link>
      </p>
      {MODO_DEMONSTRACAO && (
        <div className="mt-8 rounded-2xl border border-amber-200 bg-amber-50/70 p-4">
          <div className="mb-3 flex items-center gap-2">
            <Badge valor="FICTICIO">Demonstração</Badge>
            <p className="text-xs text-amber-900">Contas fictícias do seed. Clique para preencher.</p>
          </div>
          <div className="grid gap-2 sm:grid-cols-3">
            {CONTAS_DEMONSTRACAO.map((c) => (
              <button key={c.email} type="button" onClick={() => { setEmail(c.email); setSenha(c.senha) }}
                className="rounded-lg border border-amber-200 bg-white px-3 py-2 text-left text-xs transition hover:border-brand-400 hover:bg-brand-50">
                <span className="block font-semibold text-slate-800">{c.perfil}</span>
                <span className="block truncate text-slate-500">{c.email}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </AuthLayout>
  )
}
