import { useEffect, useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Alert, Badge, Button, Field } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import AuthLayout from '../layouts/AuthLayout'
import { authService } from '../services'
import { CONTAS_DEMONSTRACAO, MODO_DEMONSTRACAO } from '../utils/ambiente'

export default function Login() {
  const { usuario, login, entrarAvaliador } = useAuth()
  const navigate = useNavigate()
  const mensagem = (useLocation().state as { mensagem?: string } | null)?.mensagem
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [avaliadorAtivo, setAvaliadorAtivo] = useState(false)
  const [dominio, setDominio] = useState('')
  const [modoAvaliador, setModoAvaliador] = useState(false)

  useEffect(() => {
    authService.avaliadorAtivo().then((r) => { setAvaliadorAtivo(r.ativo); setDominio(r.dominio) }).catch(() => setAvaliadorAtivo(false))
  }, [])

  if (usuario) return <Navigate to="/" replace />

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setEnviando(true)
    try {
      await (modoAvaliador ? entrarAvaliador(email, senha) : login(email, senha))
      navigate('/')
    } catch (err) {
      setErro((err as Error).message)
    } finally {
      setEnviando(false)
    }
  }

  function alternarModo() {
    setModoAvaliador((v) => !v)
    setErro(null)
    setEmail('')
    setSenha('')
  }

  if (modoAvaliador) {
    return (
      <AuthLayout titulo="Acesso de avaliador" subtitulo="Digite seu nome e sobrenome e crie uma senha (mínimo de 4 caracteres).">
        <form onSubmit={enviar} className="space-y-4">
          <Alert tipo="info">
            No primeiro acesso, criamos a sua conta de <strong>Comprador</strong> na empresa fictícia dos avaliadores.
            Para voltar depois, use o mesmo login e a mesma senha.
          </Alert>
          {erro && <Alert>{erro}</Alert>}
          <Field label="Login" ajuda="Nome e sobrenome, por exemplo ana.silva. Se já estiver em uso, acrescente um número: ana.silva2.">
            <div className="flex items-stretch gap-2">
              <input className="input min-w-0 flex-1" required minLength={3} maxLength={60} autoComplete="username" autoCapitalize="none"
                spellCheck={false} placeholder="nome.sobrenome" value={email} onChange={(e) => setEmail(e.target.value)} />
              <span className="flex shrink-0 items-center rounded-lg border border-slate-300 bg-slate-100 px-3 text-sm text-slate-600">@{dominio}</span>
            </div>
          </Field>
          <Field label="Senha">
            <input className="input" type="password" required minLength={4} autoComplete="new-password" value={senha} onChange={(e) => setSenha(e.target.value)} />
          </Field>
          <Button type="submit" className="w-full py-2.5" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar como avaliador'}</Button>
        </form>
        <p className="mt-6 text-center text-sm text-slate-500">
          <button type="button" onClick={alternarModo} className="font-semibold text-brand-700 hover:underline">Voltar ao login</button>
        </p>
      </AuthLayout>
    )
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
      {avaliadorAtivo && (
        <div className="mt-6 border-t border-slate-200 pt-6">
          <Button type="button" variant="secondary" className="w-full py-2.5" onClick={alternarModo}>Entrar como avaliador</Button>
          <p className="mt-2 text-center text-xs text-slate-500">Sem cadastro: seu nome.sobrenome e uma senha, com acesso de Comprador.</p>
        </div>
      )}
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
