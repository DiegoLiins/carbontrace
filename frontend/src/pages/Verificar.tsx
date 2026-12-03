import { Link, useParams } from 'react-router-dom'
import { Carregando, Icone } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { simposioService } from '../services'
import { dataHora, status, tipoProjeto, toneladas } from '../utils/format'

/** Página pública aberta pelo QR Code do certificado: confere o HASH no ledger, sem login. */
export default function Verificar() {
  const { hash = '' } = useParams()
  const v = useApi(`verificar-${hash}`, () => simposioService.verificar(hash))
  const r = v.dados
  const ok = r?.integro && r.status === 'CONCLUIDA'

  return (
    <div className="min-h-screen bg-gradient-to-br from-brand-900 via-brand-800 to-emerald-600 px-4 py-8">
      <div className="mx-auto max-w-xl">
        <div className="mb-6 flex items-center justify-center gap-2 text-white">
          <img src="/favicon.svg" alt="" className="h-9 w-9" />
          <span className="text-xl font-bold">CarbonTrace</span>
        </div>
        <div className="rounded-2xl bg-white p-6 shadow-xl">
          {v.carregando ? <Carregando texto="Conferindo o registro no ledger…" /> : !r ? (
            <div className="text-center">
              <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-rose-100 text-rose-600"><Icone nome="alerta" className="h-7 w-7" /></span>
              <h1 className="mt-3 text-xl font-bold text-slate-900">Registro não encontrado</h1>
              <p className="mt-1 text-sm text-slate-600">{v.erro ?? 'Nenhum registro do ledger tem este HASH.'}</p>
            </div>
          ) : (
            <>
              <div className="text-center">
                <span className={`mx-auto flex h-14 w-14 items-center justify-center rounded-full ${ok ? 'bg-emerald-100 text-emerald-600' : 'bg-rose-100 text-rose-600'}`}>
                  <Icone nome={ok ? 'check' : 'alerta'} className="h-7 w-7" />
                </span>
                <h1 className="mt-3 text-xl font-bold text-slate-900">{ok ? 'Registro autêntico' : 'Registro com divergência'}</h1>
                <p className="mt-1 text-sm text-slate-600">
                  {ok ? 'O HASH recalculado agora confere com o gravado no ledger: os dados desta compra não foram alterados.'
                    : r.motivos.join('; ') || `Situação da transação: ${status(r.status)}`}
                </p>
              </div>
              <div className="mt-6 space-y-2">
                {r.itens.map((i) => (
                  <div key={i.codigo_rastreabilidade} className="rounded-xl bg-brand-50 px-4 py-3">
                    <p className="text-xs font-semibold uppercase text-brand-700">{tipoProjeto(i.tipo_projeto)}</p>
                    <p className="font-semibold text-slate-900">{i.projeto}</p>
                    <p className="text-sm text-slate-600">{toneladas(i.quantidade)}</p>
                    <p className="font-mono text-xs text-slate-500">{i.codigo_rastreabilidade}</p>
                  </div>
                ))}
              </div>
              <dl className="mt-5 grid grid-cols-2 gap-3 text-sm">
                <div><dt className="label">Comprador</dt><dd className="text-slate-800">{r.comprador}</dd></div>
                <div><dt className="label">Vendedor</dt><dd className="text-slate-800">{r.vendedor}</dd></div>
                <div><dt className="label">Aprovada em</dt><dd className="text-slate-800">{dataHora(r.data_auditoria)}</dd></div>
                <div><dt className="label">Gravada no ledger</dt><dd className="text-slate-800">{dataHora(r.registrado_em)}</dd></div>
                <div className="col-span-2"><dt className="label">HASH (SHA-256)</dt><dd className="break-all font-mono text-xs text-slate-700">{r.hash_atual}</dd></div>
                <div className="col-span-2"><dt className="label">HASH anterior na cadeia</dt><dd className="break-all font-mono text-xs text-slate-500">{r.hash_anterior ?? 'Início da cadeia'}</dd></div>
              </dl>
            </>
          )}
          <Link to="/login" className="mt-6 block rounded-lg bg-brand-600 px-4 py-2.5 text-center text-sm font-semibold text-white hover:bg-brand-700">Conhecer o CarbonTrace</Link>
        </div>
        <p className="mt-4 text-center text-xs text-brand-100">Projeto acadêmico. Dados demonstrativos; não substitui certificação ambiental oficial.</p>
      </div>
    </div>
  )
}
