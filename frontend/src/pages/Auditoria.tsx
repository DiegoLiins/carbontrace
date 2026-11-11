import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Abas, Alert, Badge, Button, ButtonLink, Card, Carregando, Icone, PageHeader, Stat, Tabela, Vazio } from '../components/ui'
import { ValidarCreditoModal } from '../components/creditos/ModaisCredito'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { auditoriaService } from '../services/auditoria'
import { creditosService } from '../services/creditos'
import { dataHora, ENTIDADES, TIPOS, toneladas } from '../utils/format'
import type { Auditoria as ResultadoAuditoria, Credito } from '../types'

type Aba = 'validacao' | 'hash'

export default function Auditoria() {
  const { tem } = useAuth()
  const [aba, setAba] = useState<Aba>(tem('AUDITOR') ? 'validacao' : 'hash')
  const pendentes = useApi('pendentes', () => creditosService.listar({ status: 'PENDENTE' }))
  const historico = useApi('auditorias', () => auditoriaService.historico(20))
  const [validando, setValidando] = useState<Credito | null>(null)
  const [msg, setMsg] = useState<string | null>(null)
  const [ultima, setUltima] = useState<ResultadoAuditoria | null>(null)
  const [executando, setExecutando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  async function executar() {
    setExecutando(true)
    setErro(null)
    try {
      setUltima(await auditoriaService.executar())
      historico.recarregar()
    } catch (e) {
      setErro((e as Error).message)
    } finally {
      setExecutando(false)
    }
  }

  return (
    <>
      <PageHeader titulo="Módulo de auditoria" subtitulo="Validação independente dos créditos e verificação da integridade dos registros por HASH." />
      <Abas<Aba> ativa={aba} onTrocar={setAba} abas={[
        { id: 'validacao', rotulo: 'Validação de créditos', contador: pendentes.dados?.length },
        { id: 'hash', rotulo: 'Auditoria de HASH' },
      ]} />
      {msg && <div className="mb-4"><Alert tipo="sucesso">{msg}</Alert></div>}

      {aba === 'validacao' && (
        <Card title="Créditos aguardando validação" subtitle={tem('AUDITOR') ? 'Analise cada lote e registre seu parecer.' : 'Somente auditores podem registrar validações.'}>
          {pendentes.erro && <Alert>{pendentes.erro}</Alert>}
          {pendentes.carregando && !pendentes.dados ? <Carregando /> : pendentes.dados?.length === 0 ? <Vazio icone="check">Nenhum crédito pendente de validação.</Vazio> : (
            <Tabela colunas={['Serial', 'Projeto', 'Tipo', 'Ano', 'Quantidade', 'Registrado em', '']}>
              {pendentes.dados?.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="td pl-5"><Link to={`/creditos/${c.id}`} className="font-mono text-xs text-brand-700 hover:underline">{c.codigo_serial}</Link></td>
                  <td className="td"><Link to={`/projetos/${c.projeto.id}`} className="hover:text-brand-700">{c.projeto.nome}</Link></td>
                  <td className="td">{TIPOS[c.projeto.tipo]}</td>
                  <td className="td">{c.ano_referencia}</td>
                  <td className="td whitespace-nowrap">{toneladas(c.toneladas_co2)}</td>
                  <td className="td whitespace-nowrap">{dataHora(c.criado_em)}</td>
                  <td className="td pr-5 text-right">{tem('AUDITOR') && <Button onClick={() => setValidando(c)}>Validar</Button>}</td>
                </tr>
              ))}
            </Tabela>
          )}
        </Card>
      )}

      {aba === 'hash' && (
        <>
          <Card className="mb-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-start gap-4">
                <span className="rounded-xl bg-brand-50 p-3 text-brand-700"><Icone nome="escudo" className="h-6 w-6" /></span>
                <div className="max-w-2xl text-sm text-slate-600">
                  <p className="font-semibold text-slate-800">Auditoria completa da cadeia</p>
                  <p>Recalcula em código o HASH de cada crédito, validação e transação e confere o encadeamento com o registro anterior. Qualquer alteração direta no banco é detectada.</p>
                  <p className="mt-1 text-xs text-amber-700">O padrão de HASH ainda é provisório e será definido com o responsável pelo banco de dados.</p>
                </div>
              </div>
              <div className="flex gap-2">
                <ButtonLink to="/integridade" variant="secondary">Ver cadeia</ButtonLink>
                <Button onClick={executar} disabled={executando}>{executando ? 'Auditando…' : 'Executar auditoria'}</Button>
              </div>
            </div>
          </Card>
          {erro && <div className="mb-4"><Alert>{erro}</Alert></div>}
          {ultima && (
            <div className="mb-6">
              <Alert tipo={ultima.integro ? 'sucesso' : 'erro'}>
                <strong>{ultima.integro ? 'Base íntegra.' : 'Divergências detectadas.'}</strong> {ultima.registros_integros}/{ultima.total_registros} registros íntegros · {ultima.divergencias} divergência(s).
                {ultima.detalhes && ultima.detalhes.length > 0 && (
                  <ul className="mt-2 list-disc pl-5">{ultima.detalhes.map((d, i) => <li key={i}>{ENTIDADES[d.entidade] ?? d.entidade} #{d.entidade_id}: {d.motivo}</li>)}</ul>
                )}
              </Alert>
            </div>
          )}
          {historico.dados?.[0] && (
            <div className="mb-6 grid gap-4 sm:grid-cols-3">
              <Stat label="Última auditoria" valor={historico.dados[0].integro ? 'Íntegra' : 'Divergente'} detalhe={dataHora(historico.dados[0].criado_em)} icone="escudo" tom={historico.dados[0].integro ? 'verde' : 'ambar'} />
              <Stat label="Registros verificados" valor={historico.dados[0].total_registros} icone="cadeia" tom="azul" />
              <Stat label="Divergências na última" valor={historico.dados[0].divergencias} icone="relogio" tom="violeta" />
            </div>
          )}
          <Card title="Auditorias recentes">
            {historico.erro && <Alert>{historico.erro}</Alert>}
            {historico.dados?.length === 0 ? <Vazio icone="escudo">Nenhuma auditoria executada.</Vazio> : (
              <Tabela colunas={['Data', 'Executor', 'Registros íntegros', 'Divergências', 'Resultado']}>
                {historico.dados?.map((a) => (
                  <tr key={a.id}>
                    <td className="td pl-5 whitespace-nowrap">{dataHora(a.criado_em)}</td>
                    <td className="td">{a.executor.nome}</td>
                    <td className="td">{a.registros_integros}/{a.total_registros}</td>
                    <td className="td">{a.divergencias}</td>
                    <td className="td pr-5"><Badge valor={a.integro ? 'INTEGRO' : 'DIVERGENTE'}>{a.integro ? 'Íntegro' : 'Divergente'}</Badge></td>
                  </tr>
                ))}
              </Tabela>
            )}
          </Card>
        </>
      )}

      {validando && <ValidarCreditoModal credito={validando} onFechar={() => setValidando(null)} onOk={(m) => { setValidando(null); setMsg(m); pendentes.recarregar() }} />}
    </>
  )
}
