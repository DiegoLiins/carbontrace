import type { CreditosETon, Credito, Dashboard, IndicadoresDashboard, Projeto, StatusCredito, TipoProjeto } from '../types'

const somar = (lista: Credito[]): CreditosETon => ({
  creditos: lista.length,
  toneladas: lista.reduce((s, c) => s + Number(c.toneladas_co2), 0),
})

const mesUtc = (iso: string) => (iso.endsWith('Z') ? iso : `${iso}Z`).slice(0, 7)

/**
 * Monta os indicadores do dashboard a partir das respostas da API.
 * Premissas documentadas em docs/criterios-co2.md (seção "Indicadores do dashboard").
 */
export function montarIndicadores(d: Dashboard, creditos: Credito[], projetos: Projeto[]): IndicadoresDashboard {
  const por = (...s: StatusCredito[]) => creditos.filter((c) => s.includes(c.status))
  const aprovados = por('VALIDADO', 'VENDIDO')
  const comStatus = (s: StatusCredito) => new Set(por(s).map((c) => c.projeto.id))
  const aprovadosPorProjeto = new Set(aprovados.map((c) => c.projeto.id))

  const meses = new Map<string, IndicadoresDashboard['evolucaoMensal'][number]>()
  const mes = (m: string) => {
    if (!meses.has(m)) meses.set(m, { mes: m, creditosGerados: 0, toneladasGeradas: 0, transacoes: 0, toneladasComercializadas: 0 })
    return meses.get(m)!
  }
  creditos.forEach((c) => {
    const m = mes(mesUtc(c.criado_em))
    m.creditosGerados += 1
    m.toneladasGeradas += Number(c.toneladas_co2)
  })
  d.transacoes_por_mes.forEach((t) => {
    const m = mes(t.mes)
    m.transacoes += t.quantidade
    m.toneladasComercializadas += t.toneladas
  })

  const tipos = new Map<TipoProjeto, { creditosAprovados: number; toneladasEvitadas: number }>()
  aprovados.forEach((c) => {
    const t = tipos.get(c.projeto.tipo) ?? { creditosAprovados: 0, toneladasEvitadas: 0 }
    t.creditosAprovados += 1
    t.toneladasEvitadas += Number(c.toneladas_co2)
    tipos.set(c.projeto.tipo, t)
  })

  const projetosMap = new Map<number, IndicadoresDashboard['porProjeto'][number]>()
  aprovados.forEach((c) => {
    const p = projetosMap.get(c.projeto.id) ?? { projetoId: c.projeto.id, projeto: c.projeto.nome, toneladasEvitadas: 0, toneladasComercializadas: 0 }
    p.toneladasEvitadas += Number(c.toneladas_co2)
    if (c.status === 'VENDIDO') p.toneladasComercializadas += Number(c.toneladas_co2)
    projetosMap.set(c.projeto.id, p)
  })

  const statusOrdem: StatusCredito[] = ['PENDENTE', 'VALIDADO', 'VENDIDO', 'REJEITADO']

  return {
    projetos: {
      total: projetos.length,
      ativos: projetos.filter((p) => p.status === 'ATIVO').length,
      comCreditosPendentes: comStatus('PENDENTE').size,
      comCreditosAprovados: aprovadosPorProjeto.size,
    },
    creditos: {
      gerados: somar(creditos),
      pendentes: somar(por('PENDENTE')),
      aprovados: somar(aprovados),
      disponiveis: somar(creditos.filter((c) => c.status === 'VALIDADO' && c.a_venda)),
      comercializados: somar(por('VENDIDO')),
      rejeitados: somar(por('REJEITADO')),
    },
    transacoes: { quantidade: d.total_transacoes, volumeFinanceiro: Number(d.volume_financeiro) },
    toneladasEvitadas: somar(aprovados).toneladas,
    evolucaoMensal: [...meses.values()].sort((a, b) => a.mes.localeCompare(b.mes)),
    porStatus: statusOrdem.map((s) => ({ status: s, ...somar(por(s)) })),
    porTipo: [...tipos.entries()].map(([tipo, v]) => ({ tipo, ...v })).sort((a, b) => b.toneladasEvitadas - a.toneladasEvitadas),
    porProjeto: [...projetosMap.values()].sort((a, b) => b.toneladasEvitadas - a.toneladasEvitadas).slice(0, 8),
    ultimaAuditoria: d.ultima_auditoria,
    ultimasTransacoes: d.ultimas_transacoes,
    geradoEm: new Date().toISOString(),
  }
}
