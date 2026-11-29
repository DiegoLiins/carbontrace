import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Alert, ButtonLink, Card, Carregando, StatusBadge, Vazio } from '../ui'
import { EtapasCompra } from '../compras'
import { Indicador } from './Indicador'
import { useApi } from '../../hooks/useApi'
import { auditoriaService, creditosService, organizacoesService, projetosService, transacoesService, validacaoService } from '../../services'
import { livre, resumoCompras } from '../../utils/compras'
import { dataHora, inteiro, moeda, numero, tipoProjeto, toneladas } from '../../utils/format'

export function Secao({ titulo, descricao, acao }: { titulo: string; descricao: string; acao?: ReactNode }) {
  return (
    <div className="mb-3 mt-8 flex flex-wrap items-end justify-between gap-2">
      <div>
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">{titulo}</h2>
        <p className="text-xs text-slate-500">{descricao}</p>
      </div>
      {acao}
    </div>
  )
}

const soma = <T,>(lista: T[], f: (x: T) => string | number | null | undefined) => lista.reduce((s, x) => s + Number(f(x) ?? 0), 0)

function Grade({ children, colunas = 4 }: { children: ReactNode; colunas?: 3 | 4 }) {
  return <div className={`grid gap-4 sm:grid-cols-2 ${colunas === 4 ? 'xl:grid-cols-4' : 'xl:grid-cols-3'}`}>{children}</div>
}

function Lista({ vazio, children }: { vazio: string; children: ReactNode[] }) {
  return <Card>{children.length ? <ul className="divide-y divide-slate-100">{children}</ul> : <Vazio>{vazio}</Vazio>}</Card>
}

function Linha({ to, titulo, detalhe, direita }: { to: string; titulo: ReactNode; detalhe?: ReactNode; direita?: ReactNode }) {
  return (
    <li className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
      <div className="min-w-0">
        <Link to={to} className="font-medium text-slate-800 hover:text-brand-700">{titulo}</Link>
        {detalhe && <p className="text-xs text-slate-500">{detalhe}</p>}
      </div>
      {direita}
    </li>
  )
}

/** Comprador: suas compras, o que está à venda e os últimos pedidos. */
export function PainelComprador() {
  const compras = useApi('dashboard-compras', () => transacoesService.listar(undefined, 'compras'))
  const ofertas = useApi('dashboard-ofertas', () => creditosService.ofertas())
  if (compras.erro || ofertas.erro) return <Alert>{compras.erro ?? ofertas.erro}</Alert>
  if (!compras.dados || !ofertas.dados) return <Carregando />
  const r = resumoCompras(compras.dados)
  const anuncios = ofertas.dados
  const menor = anuncios.length ? Math.min(...anuncios.map((o) => Number(o.preco_tco2e))) : 0
  return (
    <>
      <Secao titulo="Minhas compras" descricao="Totais da sua empresa: só entram compras concluídas (aprovadas pelo Auditor)." />
      <Grade>
        <Indicador titulo="Compras concluídas" valor={inteiro(r.concluidas)} unidade="compras" icone="check" />
        <Indicador titulo="CO₂ compensado" valor={numero(r.tco2e)} unidade="tCO₂e" tom="azul" icone="folha" ajuda="Soma das toneladas das compras concluídas." />
        <Indicador titulo="Valor investido" valor={moeda(r.valor)} unidade="" tom="violeta" icone="moeda" />
        <Indicador titulo="Em auditoria" valor={inteiro(r.pendentes)} unidade="pedidos" tom="ambar" icone="relogio" ajuda="Pedidos aguardando a aprovação do Auditor." />
      </Grade>

      <Secao titulo="No Marketplace agora" descricao="Créditos validados pelo Auditor e anunciados pelos vendedores." acao={<ButtonLink to="/mercado" variant="secondary">Ver Marketplace</ButtonLink>} />
      <Grade colunas={3}>
        <Indicador titulo="Anúncios ativos" valor={inteiro(anuncios.length)} unidade="anúncios" icone="loja" tom="teal" />
        <Indicador titulo="Disponível para compra" valor={numero(soma(anuncios, livre))} unidade="tCO₂e" icone="folha" />
        <Indicador titulo="Menor preço" valor={moeda(menor)} unidade="/tCO₂e" icone="moeda" tom="violeta" />
      </Grade>

      <Secao titulo="Últimos pedidos" descricao="Andamento das compras mais recentes." acao={<ButtonLink to="/minhas-compras" variant="secondary">Minhas compras</ButtonLink>} />
      <Lista vazio="Nenhuma compra ainda.">
        {compras.dados.filter((t) => t.tipo === 'COMPRA_VENDA').slice(0, 3).map((t) => (
          <Linha key={t.id_transacao} to={`/minhas-compras/${t.id_transacao}`} titulo={`#${t.id_transacao} · ${t.itens[0]?.credito.projeto.nome ?? ''}`}
            detalhe={`${toneladas(t.quantidade_total)} · ${moeda(t.valor_total)} · ${dataHora(t.data_transacao)}`} direita={<EtapasCompra transacao={t} compacto />} />
        ))}
      </Lista>
    </>
  )
}

/** Vendedor: projetos, saldo, anúncios e vendas da própria empresa. */
export function PainelVendedor() {
  const projetos = useApi('dashboard-meus-projetos', () => projetosService.listar({ meus: true }))
  const carteira = useApi('dashboard-carteira', () => creditosService.carteira())
  const ofertas = useApi('dashboard-minhas-ofertas', () => creditosService.minhasOfertas())
  const vendas = useApi('dashboard-vendas', () => transacoesService.listar(undefined, 'vendas'))
  const erro = projetos.erro ?? carteira.erro ?? ofertas.erro ?? vendas.erro
  if (erro) return <Alert>{erro}</Alert>
  if (!projetos.dados || !carteira.dados || !ofertas.dados || !vendas.dados) return <Carregando />
  const p = projetos.dados
  const ativas = ofertas.dados.filter((o) => o.status === 'ATIVA')
  const v = resumoCompras(vendas.dados)
  return (
    <>
      <Secao titulo="Meus projetos" descricao="Projetos da sua empresa e a situação na certificadora." acao={<ButtonLink to="/projetos" variant="secondary">Ver projetos</ButtonLink>} />
      <Grade>
        <Indicador titulo="Total" valor={inteiro(p.length)} unidade="projetos" icone="folha" />
        <Indicador titulo="Em análise" valor={inteiro(p.filter((x) => x.status === 'EM_ANALISE' || x.status === 'AGUARDANDO_CERTIFICACAO').length)} unidade="projetos" tom="ambar" icone="relogio" ajuda="Em análise ou aguardando a certificadora." />
        <Indicador titulo="Aprovados" valor={inteiro(p.filter((x) => x.status === 'APROVADO').length)} unidade="projetos" icone="check" />
        <Indicador titulo="Rejeitados" valor={inteiro(p.filter((x) => x.status === 'REJEITADO').length)} unidade="projetos" tom="slate" icone="folha" />
      </Grade>

      <Secao titulo="Créditos e vendas" descricao="Saldo da carteira, anúncios ativos e vendas concluídas (aprovadas pelo Auditor)." />
      <Grade>
        <Indicador titulo="Saldo em carteira" valor={numero(soma(carteira.dados.filter((c) => c.credito.status !== 'CANCELADO'), (c) => c.quantidade_disponivel))} unidade="tCO₂e" icone="moeda" tom="teal" />
        <Indicador titulo="Em anúncios" valor={numero(soma(ativas, (o) => o.quantidade_restante))} unidade="tCO₂e" icone="loja" tom="azul" secundario={`${inteiro(ativas.length)} anúncios ativos`} />
        <Indicador titulo="Vendido" valor={numero(v.tco2e)} unidade="tCO₂e" icone="setas" tom="violeta" secundario={`${inteiro(v.concluidas)} vendas · ${moeda(v.valor)} recebidos`} />
        <Indicador titulo="Pedidos em auditoria" valor={inteiro(v.pendentes)} unidade="pedidos" icone="relogio" tom="ambar" ajuda="Compras dos seus anúncios aguardando o Auditor." />
      </Grade>

      <Secao titulo="Projetos recentes" descricao="Últimos projetos cadastrados pela sua empresa." />
      <Lista vazio="Nenhum projeto cadastrado.">
        {p.slice(0, 4).map((x) => <Linha key={x.id_projeto} to={`/projetos/${x.id_projeto}`} titulo={x.nome} detalhe={tipoProjeto(x.tipo)} direita={<StatusBadge valor={x.status} />} />)}
      </Lista>
    </>
  )
}

/** Auditor: o que está esperando decisão e a última verificação da cadeia de HASH. */
export function PainelAuditor() {
  const creditos = useApi('dashboard-validacoes', () => validacaoService.pendentes())
  const pedidos = useApi('dashboard-pendentes', () => transacoesService.listar('PENDENTE').then((l) => l.filter((t) => t.tipo === 'COMPRA_VENDA')))
  const verificacoes = useApi('dashboard-verificacoes', () => auditoriaService.auditorias())
  const erro = creditos.erro ?? pedidos.erro ?? verificacoes.erro
  if (erro) return <Alert>{erro}</Alert>
  if (!creditos.dados || !pedidos.dados || !verificacoes.dados) return <Carregando />
  const ultima = verificacoes.dados[0]
  return (
    <>
      <Secao titulo="Pendências" descricao="Itens que dependem da sua decisão." acao={<ButtonLink to="/auditoria" variant="secondary">Ir para a auditoria</ButtonLink>} />
      <Grade colunas={3}>
        <Indicador titulo="Créditos para validar" valor={inteiro(creditos.dados.length)} unidade="lotes" icone="moeda" tom="ambar" secundario={toneladas(soma(creditos.dados, (c) => c.quantidade_tco2e))} />
        <Indicador titulo="Compras para auditar" valor={inteiro(pedidos.dados.length)} unidade="pedidos" icone="escudo" tom="ambar" secundario={`${toneladas(soma(pedidos.dados, (t) => t.quantidade_total))} · ${moeda(soma(pedidos.dados, (t) => t.valor_total))}`} />
        <Indicador titulo="Última verificação do HASH" valor={!ultima?.detalhes ? '—' : ultima.detalhes.integro ? 'Íntegra' : 'Com divergência'} unidade=""
          icone="cadeia" tom={!ultima?.detalhes || ultima.detalhes.integro ? 'verde' : 'slate'}
          secundario={ultima ? `${dataHora(ultima.data_hora)} · ${inteiro(ultima.detalhes?.total_registros ?? 0)} registros` : 'Nenhuma verificação feita'} />
      </Grade>

      <div className="grid gap-6 lg:grid-cols-2">
        <div>
          <Secao titulo="Créditos aguardando validação" descricao="Lotes emitidos que ainda não podem ser vendidos." />
          <Lista vazio="Nenhum crédito pendente.">
            {creditos.dados.slice(0, 5).map((c) => <Linha key={c.id_credito} to={`/creditos/${c.id_credito}`} titulo={c.projeto.nome} detalhe={`${c.codigo_rastreabilidade} · ${toneladas(c.quantidade_tco2e)}`} />)}
          </Lista>
        </div>
        <div>
          <Secao titulo="Compras aguardando auditoria" descricao="Pedidos PENDENTES; o saldo só muda após a aprovação." />
          <Lista vazio="Nenhuma compra pendente.">
            {pedidos.dados.slice(0, 5).map((t) => <Linha key={t.id_transacao} to="/auditoria" titulo={`#${t.id_transacao} · ${t.empresa_destino.razao_social}`} detalhe={`${toneladas(t.quantidade_total)} de ${t.empresa_origem.razao_social}`} direita={<span className="text-sm font-semibold">{moeda(t.valor_total)}</span>} />)}
          </Lista>
        </div>
      </div>
    </>
  )
}

/** Certificadora: projetos aguardando a decisão dela e o histórico de decisões. */
export function PainelCertificadora() {
  const projetos = useApi('dashboard-certificacao', () => projetosService.listar({ meus: true }))
  if (projetos.erro) return <Alert>{projetos.erro}</Alert>
  if (!projetos.dados) return <Carregando />
  const p = projetos.dados
  const aguardando = p.filter((x) => x.status === 'AGUARDANDO_CERTIFICACAO')
  return (
    <>
      <Secao titulo="Certificação" descricao="Projetos enviados para a sua certificadora." acao={<ButtonLink to="/certificacao" variant="secondary">Ir para a certificação</ButtonLink>} />
      <Grade colunas={3}>
        <Indicador titulo="Aguardando decisão" valor={inteiro(aguardando.length)} unidade="projetos" icone="relogio" tom="ambar" />
        <Indicador titulo="Aprovados" valor={inteiro(p.filter((x) => x.status === 'APROVADO').length)} unidade="projetos" icone="check" />
        <Indicador titulo="Rejeitados" valor={inteiro(p.filter((x) => x.status === 'REJEITADO').length)} unidade="projetos" icone="folha" tom="slate" />
      </Grade>
      <Secao titulo="Aguardando certificação" descricao="Analise a documentação e aprove (emitindo os créditos) ou rejeite." />
      <Lista vazio="Nenhum projeto aguardando.">
        {aguardando.map((x) => <Linha key={x.id_projeto} to={`/projetos/${x.id_projeto}`} titulo={x.nome} detalhe={`${x.empresa.razao_social} · ${tipoProjeto(x.tipo)}`} direita={<StatusBadge valor={x.status} />} />)}
      </Lista>
    </>
  )
}

/** Administrador: o que precisa de aprovação antes do painel geral. */
export function PendenciasAdmin() {
  const empresas = useApi('dashboard-empresas-pendentes', () => organizacoesService.empresas('PENDENTE'))
  if (!empresas.dados?.length) return null
  return (
    <div className="mb-6">
      <Alert tipo="info">
        <strong>{inteiro(empresas.dados.length)} empresa(s) aguardando aprovação:</strong> {empresas.dados.slice(0, 3).map((e) => e.razao_social).join(', ')}.{' '}
        <Link to="/empresas" className="font-semibold underline">Revisar empresas</Link>
      </Alert>
    </div>
  )
}
