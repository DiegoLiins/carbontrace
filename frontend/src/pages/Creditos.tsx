import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert, Button, Card, Carregando, Icone, PageHeader, Tabela, Vazio } from '../components/ui'
import { GerarCreditoModal } from '../components/creditos/ModaisCredito'
import { StatusCredito } from '../components/creditos/StatusCredito'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService, type FiltrosCredito } from '../services/creditos'
import { moeda, STATUS_CREDITO, toneladas } from '../utils/format'

export default function Creditos() {
  const { tem } = useAuth()
  const participante = tem('VENDEDOR', 'COMPRADOR')
  const [f, setF] = useState<FiltrosCredito>({ status: '', meus: participante })
  const { dados, erro, carregando, recarregar } = useApi(JSON.stringify(f), () => creditosService.listar(f))
  const [gerando, setGerando] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)

  return (
    <>
      <PageHeader titulo={participante && f.meus ? 'Meus créditos' : 'Créditos de carbono'}
        subtitulo="Cada crédito representa um lote de toneladas de CO₂ equivalente (tCO₂e) evitadas por um projeto, em um ano de referência."
        acoes={tem('VENDEDOR', 'ADMIN') && <Button onClick={() => setGerando(true)}><Icone nome="mais" className="h-4 w-4" />Registrar geração</Button>} />
      {msg && <div className="mb-4"><Alert tipo="sucesso">{msg}</Alert></div>}
      <Card>
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <select className="input w-full sm:w-52" value={f.status} onChange={(e) => setF({ ...f, status: e.target.value as FiltrosCredito['status'] })} aria-label="Status">
            <option value="">Todos os status</option>
            {Object.entries(STATUS_CREDITO).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <label className="flex items-center gap-2 text-sm text-slate-600">
            <input type="checkbox" checked={!!f.meus} onChange={(e) => setF({ ...f, meus: e.target.checked })} /> Somente os que possuo
          </label>
        </div>
        {erro && <Alert>{erro}</Alert>}
        {carregando && !dados ? <Carregando /> : dados?.length === 0 ? <Vazio icone="moeda">Nenhum crédito encontrado.</Vazio> : (
          <Tabela colunas={['Serial', 'Projeto de origem', 'Ano', 'Quantidade', 'Status', 'Proprietário', 'Preço/t']}>
            {dados?.map((c) => (
              <tr key={c.id} className="hover:bg-slate-50">
                <td className="td pl-5"><Link to={`/creditos/${c.id}`} className="font-mono text-xs text-brand-700 hover:underline">{c.codigo_serial}</Link></td>
                <td className="td"><Link to={`/projetos/${c.projeto.id}`} className="hover:text-brand-700">{c.projeto.nome}</Link></td>
                <td className="td">{c.ano_referencia}</td>
                <td className="td whitespace-nowrap">{toneladas(c.toneladas_co2)}</td>
                <td className="td"><StatusCredito credito={c} /></td>
                <td className="td">{c.proprietario.nome}</td>
                <td className="td pr-5">{c.preco_tonelada ? moeda(c.preco_tonelada) : '—'}</td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>
      {gerando && <GerarCreditoModal onFechar={() => setGerando(false)} onOk={(m) => { setGerando(false); setMsg(m); recarregar() }} />}
    </>
  )
}
