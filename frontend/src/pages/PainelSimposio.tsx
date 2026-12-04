import { Link } from 'react-router-dom'
import { Carregando, QrCode } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { useIntervalo } from '../hooks/useIntervalo'
import { simposioService } from '../services'
import type { ResumoPainel } from '../types'
import { inteiro, moeda, numero, status, tipoProjeto, toneladas } from '../utils/format'

const COR: Record<string, string> = { PENDENTE: 'bg-amber-400/20 text-amber-200', CONCLUIDA: 'bg-emerald-400/20 text-emerald-200', CANCELADA: 'bg-rose-400/20 text-rose-200' }

function hora(v: string) {
  return new Date(v.endsWith('Z') ? v : `${v}Z`).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
}

function Linha({ t, mostrarStatus = true }: { t: ResumoPainel; mostrarStatus?: boolean }) {
  return (
    <li className="flex items-center justify-between gap-4 rounded-xl bg-white/5 px-4 py-3">
      <div className="min-w-0">
        <p className="truncate font-semibold">{t.projeto ?? `Pedido #${t.id_transacao}`}</p>
        <p className="truncate text-sm text-emerald-100/70">{t.solicitante} · {tipoProjeto(t.tipo_projeto)} · {hora(t.data_transacao)}</p>
      </div>
      <div className="shrink-0 text-right">
        <p className="font-semibold">{toneladas(t.quantidade)}</p>
        {mostrarStatus && <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${COR[t.status] ?? ''}`}>{status(t.status)}</span>}
      </div>
    </li>
  )
}

/** Tela para o telão do estande: números ao vivo das compras dos avaliadores e fila do Auditor. */
export default function PainelSimposio() {
  const p = useApi('painel-simposio', simposioService.painel)
  useIntervalo(p.atualizar, 5000)
  const d = p.dados
  const site = `${window.location.origin}/login`

  return (
    <div className="min-h-screen bg-gradient-to-br from-brand-900 via-emerald-950 to-brand-800 p-6 text-white lg:p-10">
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <img src="/favicon.svg" alt="" className="h-12 w-12" />
          <div>
            <p className="text-3xl font-bold">CarbonTrace ao vivo</p>
            <p className="text-emerald-100/80">Compras feitas pelos avaliadores do simpósio, auditadas e gravadas no ledger com HASH.</p>
          </div>
        </div>
        <span className="flex items-center gap-2 text-sm text-emerald-100/80">
          <span className="relative flex h-3 w-3"><span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" /><span className="relative inline-flex h-3 w-3 rounded-full bg-emerald-400" /></span>
          Atualiza a cada 5 segundos · <Link to="/" className="underline">voltar ao sistema</Link>
        </span>
      </header>

      {!d ? <div className="mt-20"><Carregando texto="Carregando o painel…" /></div> : (
        <>
          <section className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4 [&>*]:min-w-0">
            {[
              { rotulo: 'Avaliadores participantes', valor: inteiro(d.avaliadores) },
              { rotulo: 'Compras concluídas', valor: inteiro(d.compras_concluidas) },
              { rotulo: 'tCO₂e compensadas', valor: numero(d.tco2e_compensadas), detalhe: moeda(d.valor_total) },
              { rotulo: 'Pedidos em auditoria', valor: inteiro(d.em_auditoria), detalhe: `${inteiro(d.anuncios_ativos)} anúncios no Marketplace` },
            ].map((c) => (
              <div key={c.rotulo} className="rounded-2xl bg-white/10 p-6 backdrop-blur">
                <p className="text-sm uppercase tracking-wide text-emerald-100/80">{c.rotulo}</p>
                <p className="mt-2 text-5xl font-bold">{c.valor}</p>
                {c.detalhe && <p className="mt-1 text-emerald-100/70">{c.detalhe}</p>}
              </div>
            ))}
          </section>

          <section className="mt-8 grid gap-6 xl:grid-cols-[1fr_1fr_auto] [&>*]:min-w-0">
            <div className="rounded-2xl bg-white/10 p-6">
              <h2 className="text-xl font-bold">Últimas compras dos avaliadores</h2>
              {d.ultimas.length ? <ul className="mt-4 space-y-2">{d.ultimas.map((t) => <Linha key={t.id_transacao} t={t} />)}</ul>
                : <p className="mt-4 text-emerald-100/70">Nenhuma compra ainda. Seja o primeiro!</p>}
            </div>
            <div className="rounded-2xl bg-white/10 p-6">
              <h2 className="text-xl font-bold">Fila do Auditor</h2>
              <p className="text-sm text-emerald-100/70">Cada compra só é concluída depois da aprovação de um auditor independente.</p>
              {d.fila.length ? <ul className="mt-4 space-y-2">{d.fila.map((t) => <Linha key={t.id_transacao} t={t} mostrarStatus={false} />)}</ul>
                : <p className="mt-4 text-emerald-100/70">Nenhum pedido aguardando.</p>}
            </div>
            <div className="flex flex-col items-center rounded-2xl bg-white p-6 text-center text-slate-800">
              <p className="text-lg font-bold text-brand-800">Experimente agora</p>
              <QrCode texto={site} tamanho={200} className="mt-3" />
              <p className="mt-3 max-w-[13rem] text-sm">Leia o QR Code, toque em <strong>Entrar como avaliador</strong> e use seu nome.sobrenome e uma senha.</p>
            </div>
          </section>
          {p.erro && <p className="mt-4 text-rose-200">{p.erro}</p>}
        </>
      )}
    </div>
  )
}
