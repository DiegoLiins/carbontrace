import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert, Badge, Button, ButtonLink, Card, Carregando, Dados, Icone, PageHeader, Stat, Tabela, Vazio } from '../components/ui'
import { GerarCreditoModal } from '../components/creditos/ModaisCredito'
import { StatusCredito } from '../components/creditos/StatusCredito'
import { useApi } from '../hooks/useApi'
import { useAuth } from '../hooks/useAuth'
import { creditosService } from '../services/creditos'
import { projetosService } from '../services/projetos'
import { relatoriosService } from '../services/relatorios'
import { data, moeda, numero, TIPOS, toneladas } from '../utils/format'

export default function ProjetoDetalhes() {
  const id = Number(useParams().id)
  const { usuario, tem } = useAuth()
  const projeto = useApi(`projeto-${id}`, () => projetosService.obter(id))
  const creditos = useApi(`creditos-projeto-${id}`, () => creditosService.listar({ projeto_id: id }))
  const relatorio = useApi(`relatorio-projeto-${id}`, () => relatoriosService.co2({ projeto_id: id }))
  const [gerando, setGerando] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)
  const [erroAcao, setErroAcao] = useState<string | null>(null)

  if (projeto.erro) return <Alert>{projeto.erro}</Alert>
  const p = projeto.dados
  if (!p) return <Carregando />

  const dono = tem('ADMIN') || p.proprietario.id === usuario?.id
  const pendentes = creditos.dados?.filter((c) => c.status === 'PENDENTE').length ?? 0

  async function alternarStatus() {
    setErroAcao(null)
    try {
      if (p!.status === 'ATIVO') await projetosService.inativar(p!.id)
      else await projetosService.reativar(p!.id)
      projeto.recarregar()
    } catch (e) {
      setErroAcao((e as Error).message)
    }
  }

  return (
    <>
      <PageHeader titulo={p.nome} voltar={{ to: '/projetos', label: 'Projetos' }}
        etiqueta={<Badge valor={p.status}>{p.status === 'ATIVO' ? 'Ativo' : 'Inativo'}</Badge>}
        subtitulo={<span className="inline-flex items-center gap-1.5"><Icone nome="mapa" className="h-4 w-4" />{p.localizacao} · {TIPOS[p.tipo]}</span>}
        acoes={dono && (
          <>
            <ButtonLink to={`/projetos/${p.id}/editar`} variant="secondary"><Icone nome="editar" className="h-4 w-4" />Editar</ButtonLink>
            <Button variant="secondary" onClick={alternarStatus}>{p.status === 'ATIVO' ? 'Inativar' : 'Reativar'}</Button>
            {p.status === 'ATIVO' && <Button onClick={() => setGerando(true)}><Icone nome="mais" className="h-4 w-4" />Registrar geração</Button>}
          </>
        )} />
      {msg && <div className="mb-4"><Alert tipo="sucesso">{msg}</Alert></div>}
      {erroAcao && <div className="mb-4"><Alert>{erroAcao}</Alert></div>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="CO₂ evitado" valor={toneladas(relatorio.dados?.total_toneladas_evitadas)} detalhe="Créditos validados e vendidos" icone="globo" />
        <Stat label="Comercializado" valor={toneladas(relatorio.dados?.total_toneladas_vendidas)} icone="setas" tom="azul" />
        <Stat label="Créditos" valor={creditos.dados?.length ?? '—'} detalhe={`${pendentes} aguardando validação`} icone="moeda" tom="ambar" />
        <Stat label="Área" valor={p.area_hectares ? `${numero(p.area_hectares)} ha` : '—'} icone="mapa" tom="violeta" />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card title="Dados do projeto" className="lg:col-span-2">
          <Dados itens={[
            { rotulo: 'Tipo', valor: TIPOS[p.tipo] },
            { rotulo: 'Metodologia', valor: p.metodologia ?? '—' },
            { rotulo: 'Proprietário', valor: p.proprietario.nome },
            { rotulo: 'Cadastrado em', valor: data(p.criado_em) },
          ]} />
          <div className="mt-5 border-t border-slate-100 pt-5">
            <p className="label">Descrição</p>
            <p className="whitespace-pre-line text-sm text-slate-700">{p.descricao || 'Sem descrição.'}</p>
          </div>
        </Card>
        <Card title="Rastreabilidade">
          <p className="text-sm text-slate-600">Todos os créditos abaixo têm origem neste projeto. Cada registro recebe um HASH SHA-256, que é encadeado e pode ser verificado na tela de detalhes do crédito.</p>
        </Card>
      </div>

      <Card title="Créditos gerados" className="mt-6" subtitle="Lotes de tCO₂e por ano de referência">
        {creditos.carregando && !creditos.dados ? <Carregando /> : creditos.dados?.length === 0 ? <Vazio icone="moeda">Nenhum crédito registrado para este projeto.</Vazio> : (
          <Tabela colunas={['Serial', 'Ano', 'Quantidade', 'Status', 'Proprietário atual', 'Preço/t']}>
            {creditos.dados?.map((c) => (
              <tr key={c.id} className="hover:bg-slate-50">
                <td className="td pl-5"><Link to={`/creditos/${c.id}`} className="font-mono text-xs text-brand-700 hover:underline">{c.codigo_serial}</Link></td>
                <td className="td">{c.ano_referencia}</td>
                <td className="td">{toneladas(c.toneladas_co2)}</td>
                <td className="td"><StatusCredito credito={c} /></td>
                <td className="td">{c.proprietario.nome}</td>
                <td className="td pr-5">{c.preco_tonelada ? moeda(c.preco_tonelada) : '—'}</td>
              </tr>
            ))}
          </Tabela>
        )}
      </Card>

      {gerando && <GerarCreditoModal projetoId={p.id} onFechar={() => setGerando(false)} onOk={(m) => { setGerando(false); setMsg(m); creditos.recarregar() }} />}
    </>
  )
}
