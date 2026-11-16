import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Field, Modal, PageHeader, Tabela, Vazio } from '../components/ui'
import { useAcao } from '../hooks/useAcao'
import { useApi } from '../hooks/useApi'
import { projetosService } from '../services'
import { data, numero, status, tipoProjeto, toneladas } from '../utils/format'

type Alvo = { tipo: 'projeto' | 'monitoramento'; id: number; nome: string; aprovar: boolean }

export default function Certificacao() {
  const projetos = useApi('proj', () => projetosService.listar({ status: 'AGUARDANDO_CERTIFICACAO' }))
  const mons = useApi('mons', projetosService.paraCertificar)
  const acao = useAcao()
  const [alvo, setAlvo] = useState<Alvo | null>(null)
  const [parecer, setParecer] = useState('')
  const [qtd, setQtd] = useState('')
  const [ok, setOk] = useState<string | null>(null)

  async function decidir(e: FormEvent) {
    e.preventDefault()
    if (!alvo) return
    const r = alvo.tipo === 'projeto'
      ? await acao.executar(() => projetosService.decidir(alvo.id, { aprovado: alvo.aprovar, parecer, quantidade_creditos: alvo.aprovar && qtd ? qtd : null }))
      : await acao.executar(() => projetosService.decidirMonitoramento(alvo.id, { aprovado: alvo.aprovar, detalhamento: parecer }))
    if (r) {
      setOk(`${alvo.nome}: ${alvo.aprovar ? 'aprovado' : 'reprovado'}.`)
      setAlvo(null); projetos.recarregar(); mons.recarregar()
    }
  }
  const abrir = (a: Alvo) => { setAlvo(a); setParecer(''); setQtd(''); acao.setErro(null) }

  return (
    <>
      <PageHeader titulo="Certificação" subtitulo="Projetos e monitoramentos designados à sua certificadora. A aprovação emite o lote de crédito para a empresa dona do projeto, com o saldo bloqueado até a validação do auditor." />
      {ok && <div className="mb-4"><Alert tipo="sucesso">{ok}</Alert></div>}
      <Card title="Projetos aguardando certificação" className="mb-6">
        {projetos.carregando ? <Carregando /> : !projetos.dados?.length ? <Vazio icone="check">Nenhum projeto aguardando.</Vazio> : (
          <Tabela colunas={['Projeto', 'Tipo', 'Empresa', '']}>
            {projetos.dados.map((p) => (
              <tr key={p.id_projeto}>
                <td className="td pl-5"><Link className="font-medium text-brand-700 hover:underline" to={`/projetos/${p.id_projeto}`}>{p.nome}</Link></td>
                <td className="td">{tipoProjeto(p.tipo)}</td>
                <td className="td">{p.empresa.razao_social}</td>
                <td className="td pr-5"><span className="flex gap-2">
                  <Button onClick={() => abrir({ tipo: 'projeto', id: p.id_projeto, nome: p.nome, aprovar: true })}>Aprovar</Button>
                  <Button variant="danger" onClick={() => abrir({ tipo: 'projeto', id: p.id_projeto, nome: p.nome, aprovar: false })}>Rejeitar</Button>
                </span></td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
      <Card title="Monitoramentos concluídos">
        {mons.carregando ? <Carregando /> : !mons.dados?.length ? <Vazio icone="check">Nenhum monitoramento aguardando.</Vazio> : (
          <Tabela colunas={['Projeto', 'Período', 'Registros', 'Saldo líquido', '']}>
            {mons.dados.map((m) => (
              <tr key={m.id_monitoramento}>
                <td className="td pl-5"><Link className="text-brand-700 hover:underline" to={`/projetos/${m.id_projeto}`}>Projeto #{m.id_projeto}</Link></td>
                <td className="td">{data(m.periodo_inicio)} a {data(m.periodo_fim)}</td>
                <td className="td text-xs">{m.registros.map((r) => `${status(r.tipo)}: ${numero(r.quantidade_tco2e)}`).join(' · ')}</td>
                <td className="td font-semibold">{toneladas(m.saldo_liquido_tco2e)}</td>
                <td className="td pr-5"><span className="flex gap-2">
                  <Button onClick={() => abrir({ tipo: 'monitoramento', id: m.id_monitoramento, nome: `Monitoramento #${m.id_monitoramento}`, aprovar: true })}>Aprovar</Button>
                  <Button variant="danger" onClick={() => abrir({ tipo: 'monitoramento', id: m.id_monitoramento, nome: `Monitoramento #${m.id_monitoramento}`, aprovar: false })}>Reprovar</Button>
                </span></td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
      <Modal aberto={!!alvo} onFechar={() => setAlvo(null)} titulo={`${alvo?.aprovar ? 'Aprovar' : 'Reprovar'}: ${alvo?.nome ?? ''}`}>
        <form onSubmit={decidir} className="space-y-4">
          {acao.erro && <Alert>{acao.erro}</Alert>}
          {alvo?.tipo === 'projeto' && alvo.aprovar && (
            <Field label="Créditos da emissão inicial (tCO₂e)" ajuda="Opcional. Deixe vazio para emitir créditos só pelos monitoramentos.">
              <input className="input" type="number" step="0.0001" min="0" value={qtd} onChange={(e) => setQtd(e.target.value)} />
            </Field>
          )}
          {alvo?.tipo === 'monitoramento' && alvo.aprovar && <Alert tipo="info">Se o saldo líquido for positivo, um lote de crédito com esse valor é emitido.</Alert>}
          <Field label="Parecer"><textarea className="input" rows={3} value={parecer} onChange={(e) => setParecer(e.target.value)} /></Field>
          <Button type="submit" variant={alvo?.aprovar ? 'primary' : 'danger'} disabled={acao.enviando}>Confirmar</Button>
        </form>
      </Modal>
    </>
  )
}
