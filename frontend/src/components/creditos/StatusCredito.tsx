import { Badge } from '../ui'
import { STATUS_CREDITO } from '../../utils/format'
import type { Credito } from '../../types'

export function StatusCredito({ credito }: { credito: Pick<Credito, 'status' | 'a_venda'> }) {
  return (
    <span className="inline-flex flex-wrap gap-1">
      <Badge valor={credito.status}>{STATUS_CREDITO[credito.status]}</Badge>
      {credito.a_venda && credito.status === 'VALIDADO' && <Badge valor="A_VENDA">À venda</Badge>}
    </span>
  )
}
