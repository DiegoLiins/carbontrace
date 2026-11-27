import type { Oferta, Transacao } from '../types'

export const livre = (o: Oferta) => o.quantidade_livre ?? o.quantidade_restante

export const comprasConcluidas = (lista: Transacao[]) => lista.filter((t) => t.tipo === 'COMPRA_VENDA' && t.status === 'CONCLUIDA')

/** Totais das compras concluídas da empresa (tCO₂e e valor somados das transações já aprovadas pelo Auditor). */
export function resumoCompras(lista: Transacao[]) {
  const concluidas = comprasConcluidas(lista)
  return {
    concluidas: concluidas.length,
    pendentes: lista.filter((t) => t.tipo === 'COMPRA_VENDA' && t.status === 'PENDENTE').length,
    tco2e: concluidas.reduce((s, t) => s + Number(t.quantidade_total), 0),
    valor: concluidas.reduce((s, t) => s + Number(t.valor_total ?? 0), 0),
  }
}
