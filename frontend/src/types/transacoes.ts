import type { ProjetoResumo } from './projetos'
import type { UsuarioResumo } from './usuarios'

export interface Transacao {
  id: number
  codigo: string
  credito: { id: number; codigo_serial: string; projeto: ProjetoResumo }
  vendedor: UsuarioResumo
  comprador: UsuarioResumo
  toneladas_co2: string
  preco_tonelada: string
  valor_total: string
  hash_registro: string
  criado_em: string
}
