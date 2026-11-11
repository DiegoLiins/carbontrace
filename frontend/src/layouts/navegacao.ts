import type { NomeIcone } from '../components/ui'
import type { Perfil } from '../types'

export interface ItemMenu {
  to: string
  label: string
  icone: NomeIcone
  /** Perfis que veem o item. A restrição é só de navegação; a autorização real é feita no backend. */
  perfis?: Perfil[]
}

export const MENU: { secao: string; itens: ItemMenu[] }[] = [
  { secao: 'Visão geral', itens: [{ to: '/', label: 'Dashboard', icone: 'painel' }] },
  {
    secao: 'Mercado',
    itens: [
      { to: '/projetos', label: 'Projetos ambientais', icone: 'folha' },
      { to: '/creditos', label: 'Créditos', icone: 'moeda' },
      { to: '/mercado', label: 'Marketplace', icone: 'loja', perfis: ['ADMIN', 'VENDEDOR', 'COMPRADOR'] },
      { to: '/transacoes', label: 'Transações', icone: 'setas' },
    ],
  },
  {
    secao: 'Integridade',
    itens: [
      { to: '/auditoria', label: 'Auditoria', icone: 'escudo', perfis: ['ADMIN', 'AUDITOR'] },
      { to: '/integridade', label: 'Histórico de integridade', icone: 'cadeia', perfis: ['ADMIN', 'AUDITOR'] },
    ],
  },
  { secao: 'Relatórios', itens: [{ to: '/relatorios', label: 'Relatórios ambientais', icone: 'documento' }] },
  { secao: 'Administração', itens: [{ to: '/usuarios', label: 'Usuários', icone: 'usuarios', perfis: ['ADMIN'] }] },
]
