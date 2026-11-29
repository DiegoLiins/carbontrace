import type { Oferta, Transacao } from '../types'

/** Total em reais com o mesmo arredondamento da API (Decimal.quantize(0.01), meio para o par), em aritmética inteira. */
export function totalCompra(quantidade: string | number, preco: string | number) {
  const n = Math.round(Number(quantidade) * 1e4) * Math.round(Number(preco) * 100)
  const centavos = Math.floor(n / 1e4)
  const resto = n - centavos * 1e4
  return (resto > 5000 || (resto === 5000 && centavos % 2 === 1) ? centavos + 1 : centavos) / 100
}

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
