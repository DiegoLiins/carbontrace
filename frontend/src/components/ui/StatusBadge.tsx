import { status } from '../../utils/format'
import { Badge } from './Badge'

export function StatusBadge({ valor }: { valor: string }) {
  return <Badge valor={valor}>{status(valor)}</Badge>
}
