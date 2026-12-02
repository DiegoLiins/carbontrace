import { useEffect, useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { Alert, Badge, Button, Field, Icone, type NomeIcone } from '../components/ui'
import { useAuth } from '../hooks/useAuth'
import AuthLayout from '../layouts/AuthLayout'
import { authService } from '../services'
import type { Perfil } from '../types'
import { CONTAS_DEMONSTRACAO, MODO_DEMONSTRACAO } from '../utils/ambiente'

const PERFIS_VISITANTE: { perfil: Perfil; titulo: string; texto: string; icone: NomeIcone }[] = [
  { perfil: 'COMPRADOR', titulo: 'Comprador', texto: 'Compra créditos no Marketplace e acompanha os comprovantes.', icone: 'loja' },
  { perfil: 'VENDEDOR', titulo: 'Vendedor', texto: 'Cadastra projetos ambientais, recebe créditos e anuncia.', icone: 'folha' },
  { perfil: 'CERTIFICADORA', titulo: 'Certificadora', texto: 'Analisa projetos e aprova a emissão de créditos.', icone: 'documento' },
  { perfil: 'AUDITOR', titulo: 'Auditor', texto: 'Valida créditos, aprova compras e verifica a cadeia de HASH.', icone: 'escudo' },
  { perfil: 'ADMINISTRADOR', titulo: 'Administrador', texto: 'Gerencia empresas, usuários e acompanha a plataforma.', icone: 'usuarios' },
]

export default function Login() {
  const { usuario, login, entrarVisitante } = useAuth()
  const navigate = useNavigate()
  const mensagem = (useLocation().state as { mensagem?: string } | null)?.mensagem
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)
  const [visitante, setVisitante] = useState(false)
  const [entrandoComo, setEntrandoComo] = useState<Perfil | null>(null)
  const [mostrarSenha, setMostrarSenha] = useState(false)

  useEffect(() => {
    authService.visitanteAtivo().then((r) => setVisitante(r.ativo)).catch(() => setVisitante(false))
  }, [])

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

  async function entrarComo(perfil: Perfil) {
    setErro(null)
    setEntrandoComo(perfil)
    try {
      await entrarVisitante(perfil)
      navigate('/')
    } catch (err) {
      setErro((err as Error).message)
    } finally {
      setEntrandoComo(null)
    }
  }

  const formulario = (
    <form onSubmit={enviar} className="space-y-4">
      <Field label="E-mail">
        <input className="input" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />
      </Field>
      <Field label="Senha">
        <input className="input" type="password" required autoComplete="current-password" value={senha} onChange={(e) => setSenha(e.target.value)} />
      </Field>
      <Button type="submit" className="w-full py-2.5" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</Button>
    </form>
  )

  if (visitante) {
    return (
      <AuthLayout titulo="Escolha um perfil para explorar" subtitulo="Sem senha: cada acesso cria uma conta de visitante só sua, com as permissões do perfil escolhido.">
        {mensagem && <div className="mb-4"><Alert tipo="sucesso">{mensagem}</Alert></div>}
        {erro && <div className="mb-4"><Alert>{erro}</Alert></div>}
        <div className="space-y-2.5">
          {PERFIS_VISITANTE.map((p) => (
            <button key={p.perfil} type="button" disabled={entrandoComo !== null} onClick={() => entrarComo(p.perfil)}
              className="flex w-full items-center gap-4 rounded-xl border border-slate-200 bg-white px-4 py-3 text-left shadow-sm transition hover:border-brand-400 hover:bg-brand-50 disabled:opacity-60">
              <span className="rounded-lg bg-brand-50 p-2.5 text-brand-700"><Icone nome={p.icone} className="h-5 w-5" /></span>
              <span className="min-w-0 flex-1">
                <span className="block font-semibold text-slate-800">
                  {entrandoComo === p.perfil ? 'Entrando…' : `Entrar como ${p.titulo}`}
                </span>
                <span className="block text-xs text-slate-500">{p.texto}</span>
              </span>
              <Icone nome="voltar" className="h-4 w-4 rotate-180 text-slate-400" />
            </button>
          ))}
        </div>
        <p className="mt-4 text-xs text-slate-500">
          Os dados de projetos vêm de registros públicos; empresas visitantes, CNPJs, preços e compras são demonstrativos.
        </p>
        <div className="mt-6 border-t border-slate-200 pt-4">
          <button type="button" onClick={() => setMostrarSenha((v) => !v)} className="text-sm font-semibold text-brand-700 hover:underline">
            {mostrarSenha ? 'Ocultar login com senha' : 'Já tem conta? Entrar com e-mail e senha'}
          </button>
          {mostrarSenha && (
            <div className="mt-4">
              {formulario}
              <p className="mt-4 text-center text-sm text-slate-500">
                Não tem conta? <Link to="/registrar" className="font-semibold text-brand-700 hover:underline">Cadastre-se</Link>
              </p>
            </div>
          )}
        </div>
      </AuthLayout>
    )
  }

  return (
    <AuthLayout titulo="Entrar na plataforma" subtitulo="Acesse com o e-mail e a senha cadastrados.">
      <div className="space-y-4">
        {mensagem && <Alert tipo="sucesso">{mensagem}</Alert>}
        {erro && <Alert>{erro}</Alert>}
        {formulario}
      </div>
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
