import { Link, useParams } from 'react-router-dom'
import { Alert, Button, Carregando, Icone, PageHeader, QrCode } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { auditoriaService, transacoesService } from '../services'
import { data, dataHora, tipoProjeto, toneladas } from '../utils/format'

/** Certificado de compensação de uma compra concluída, com QR Code para a verificação pública do HASH. */
export default function Certificado() {
  const { id } = useParams()
  const t = useApi(`certificado-${id}`, () => transacoesService.obter(Number(id)))
  const concluida = t.dados?.status === 'CONCLUIDA'
  const registro = useApi(concluida ? `hash-${id}` : null, () => auditoriaService.verificarTransacao(Number(id)))

  if (t.erro) return <Alert>{t.erro}</Alert>
  if (!t.dados) return <Carregando />
  const c = t.dados
  if (!concluida) {
    return <Alert>O certificado fica disponível depois que o Auditor aprovar a compra. <Link to={`/minhas-compras/${c.id_transacao}`} className="font-semibold underline">Voltar ao pedido</Link></Alert>
  }
  const hash = registro.dados?.hash_atual
  const aprovacao = c.auditorias.find((a) => a.resultado === 'APROVADA')
  const url = hash ? `${window.location.origin}/verificar/${hash}` : null

  return (
    <>
      <div className="print:hidden">
        <PageHeader titulo="Certificado de compensação" voltar={{ to: `/minhas-compras/${c.id_transacao}`, label: 'Comprovante' }}
          acoes={<Button onClick={() => window.print()}><Icone nome="download" className="h-4 w-4" />Imprimir / salvar PDF</Button>} />
      </div>
      <div className="mx-auto max-w-4xl rounded-2xl border-[6px] border-double border-brand-700 bg-white p-8 shadow-sm print:shadow-none md:p-12">
        <div className="flex flex-col items-center text-center">
          <img src="/favicon.svg" alt="" className="h-14 w-14" />
          <p className="mt-2 text-sm font-semibold uppercase tracking-[0.3em] text-brand-700">CarbonTrace</p>
          <h1 className="mt-4 text-3xl font-bold text-slate-900 md:text-4xl">Certificado de Compensação de Carbono</h1>
          <p className="mt-1 font-mono text-sm text-slate-500">Nº CT-{String(c.id_transacao).padStart(6, '0')}</p>
        </div>

        <p className="mx-auto mt-8 max-w-2xl text-center text-lg leading-relaxed text-slate-700">
          Certificamos que <strong className="text-slate-900">{c.empresa_destino.razao_social}</strong> adquiriu
          {' '}<strong className="text-brand-700">{toneladas(c.quantidade_total)}</strong> em créditos de carbono validados,
          {' '}compensando o equivalente em emissões de gases de efeito estufa.
        </p>

        <div className="mt-8 space-y-3">
          {c.itens.map((i) => (
            <div key={i.id_credito} className="rounded-xl bg-brand-50 px-5 py-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">{tipoProjeto(i.credito.projeto.tipo)}</p>
              <p className="text-lg font-semibold text-slate-900">{i.credito.projeto.nome}</p>
              <p className="text-sm text-slate-600">
                {toneladas(i.quantidade)}{i.credito.projeto.certificadora ? ` · Certificadora: ${i.credito.projeto.certificadora.nome}` : ''}
              </p>
              <p className="font-mono text-xs text-slate-500">Rastreabilidade: {i.credito.codigo_rastreabilidade}</p>
            </div>
          ))}
        </div>

        <div className="mt-8 grid gap-6 border-t border-slate-200 pt-6 md:grid-cols-[1fr_auto]">
          <dl className="grid gap-3 text-sm sm:grid-cols-2">
            <div><dt className="label">Vendedor</dt><dd className="text-slate-800">{c.empresa_origem.razao_social}</dd></div>
            <div><dt className="label">Data da compra</dt><dd className="text-slate-800">{data(c.data_transacao)}</dd></div>
            <div><dt className="label">Aprovada pelo Auditor</dt><dd className="text-slate-800">{aprovacao ? `${aprovacao.auditor.nome}, ${dataHora(aprovacao.data_auditoria)}` : '—'}</dd></div>
            <div><dt className="label">Solicitada por</dt><dd className="text-slate-800">{c.solicitante.nome}</dd></div>
            <div className="sm:col-span-2">
              <dt className="label">HASH do ledger (SHA-256)</dt>
              <dd className="break-all font-mono text-xs text-slate-700">{registro.carregando ? 'Buscando o registro…' : hash ?? 'Registro não encontrado'}</dd>
            </div>
          </dl>
          {url && (
            <div className="flex flex-col items-center text-center">
              <QrCode texto={url} tamanho={150} />
              <p className="mt-2 max-w-[11rem] text-xs text-slate-500">Aponte a câmera do celular para conferir a autenticidade deste registro.</p>
            </div>
          )}
        </div>
        <p className="mt-8 text-center text-xs text-slate-400">
          Documento demonstrativo de um projeto acadêmico. Não substitui certificação ambiental oficial e não tem valor fiscal.
        </p>
      </div>
    </>
  )
}
