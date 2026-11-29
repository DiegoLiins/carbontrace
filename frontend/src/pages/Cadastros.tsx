import { useState, type FormEvent } from 'react'
import { Alert, Button, Card, Carregando, Field, PageHeader, StatusBadge, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { organizacoesService } from '../services'

export default function Cadastros() {
  const certs = useApi('certs', () => organizacoesService.certificadoras())
  const mets = useApi('mets', () => organizacoesService.metodologias())
  const acao = useAcao()
  const [c, setC] = useState({ nome: '', cnpj: '', licenca: '', pais: 'Brasil' })
  const [m, setM] = useState({ nome: '', versao: '', descricao: '' })

  async function criarCert(e: FormEvent) {
    e.preventDefault()
    if (await acao.executar(() => organizacoesService.criarCertificadora({ ...c, cnpj: c.cnpj.replace(/\D/g, ''), licenca: c.licenca || null }))) {
      setC({ nome: '', cnpj: '', licenca: '', pais: 'Brasil' }); certs.recarregar()
    }
  }
  async function criarMet(e: FormEvent) {
    e.preventDefault()
    if (await acao.executar(() => organizacoesService.criarMetodologia({ ...m, descricao: m.descricao || null }))) {
      setM({ nome: '', versao: '', descricao: '' }); mets.recarregar()
    }
  }

  return (
    <>
      <PageHeader titulo="Certificadoras e metodologias" subtitulo="Cadastros de apoio. Usuários com perfil Certificadora são vinculados a uma certificadora na tela de Usuários." />
      {acao.erro && <div className="mb-4"><Alert>{acao.erro}</Alert></div>}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Certificadoras">
          <form onSubmit={criarCert} className="mb-4 grid gap-3 sm:grid-cols-2">
            <Field label="Nome"><input className="input" required minLength={2} value={c.nome} onChange={(e) => setC({ ...c, nome: e.target.value })} /></Field>
            <Field label="CNPJ"><input className="input" required value={c.cnpj} onChange={(e) => setC({ ...c, cnpj: e.target.value })} /></Field>
            <Field label="Licença"><input className="input" value={c.licenca} onChange={(e) => setC({ ...c, licenca: e.target.value })} /></Field>
            <Field label="País"><input className="input" required value={c.pais} onChange={(e) => setC({ ...c, pais: e.target.value })} /></Field>
            <div><Button type="submit" disabled={acao.enviando}>Cadastrar</Button></div>
          </form>
          {certs.carregando ? <Carregando /> : !certs.dados?.length ? <Vazio>Nenhuma certificadora.</Vazio> : (
            <Tabela colunas={['Nome', 'CNPJ', 'Status']}>
              {certs.dados.map((x) => (
                <tr key={x.id_certificadora}>
                  <td className="td pl-5">{x.nome}</td><td className="td font-mono text-xs">{x.cnpj}</td>
                  <td className="td pr-5"><StatusBadge valor={x.status} /></td>
                </tr>
              ))}
            </Tabela>
          )}
        </Card>
        <Card title="Metodologias">
          <form onSubmit={criarMet} className="mb-4 grid gap-3 sm:grid-cols-2">
            <Field label="Nome"><input className="input" required minLength={2} value={m.nome} onChange={(e) => setM({ ...m, nome: e.target.value })} /></Field>
            <Field label="Versão"><input className="input" required value={m.versao} onChange={(e) => setM({ ...m, versao: e.target.value })} /></Field>
            <Field label="Descrição" className="sm:col-span-2"><input className="input" value={m.descricao} onChange={(e) => setM({ ...m, descricao: e.target.value })} /></Field>
            <div><Button type="submit" disabled={acao.enviando}>Cadastrar</Button></div>
          </form>
          {mets.carregando ? <Carregando /> : !mets.dados?.length ? <Vazio>Nenhuma metodologia.</Vazio> : (
            <Tabela colunas={['Nome', 'Versão', 'Situação', '']}>
              {mets.dados.map((x) => (
                <tr key={x.id_metodologia}>
                  <td className="td pl-5">{x.nome}<p className="text-xs text-slate-500">{x.descricao}</p></td>
                  <td className="td">{x.versao}</td>
                  <td className="td"><StatusBadge valor={x.ativo ? 'ATIVA' : 'INATIVA'} /></td>
                  <td className="td pr-5"><Button variant="ghost" onClick={async () => {
                    if (await acao.executar(() => organizacoesService.atualizarMetodologia(x.id_metodologia, { ativo: !x.ativo }))) mets.recarregar()
                  }}>{x.ativo ? 'Desativar' : 'Ativar'}</Button></td>
                </tr>
              ))}
            </Tabela>
          )}
        </Card>
      </div>
    </>
  )
}
