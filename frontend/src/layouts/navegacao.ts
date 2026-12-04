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
  {
    secao: 'Visão geral',
    itens: [
      { to: '/', label: 'Dashboard', icone: 'painel' },
      { to: '/painel', label: 'Painel do simpósio', icone: 'globo', perfis: ['ADMINISTRADOR', 'AUDITOR'] },
    ],
  },
  {
    secao: 'Mercado',
    itens: [
      { to: '/projetos', label: 'Projetos ambientais', icone: 'folha' },
      { to: '/creditos', label: 'Créditos e carteira', icone: 'moeda' },
      { to: '/mercado', label: 'Marketplace', icone: 'loja', perfis: ['ADMINISTRADOR', 'VENDEDOR', 'COMPRADOR'] },
      { to: '/minhas-compras', label: 'Minhas compras', icone: 'documento', perfis: ['COMPRADOR'] },
      { to: '/minhas-compras', label: 'Compras e vendas', icone: 'setas', perfis: ['VENDEDOR'] },
      { to: '/transacoes', label: 'Transações', icone: 'setas', perfis: ['ADMINISTRADOR', 'AUDITOR', 'CERTIFICADORA'] },
    ],
  },
  {
    secao: 'Validação e integridade',
    itens: [
      { to: '/certificacao', label: 'Certificação', icone: 'check', perfis: ['CERTIFICADORA'] },
      { to: '/auditoria', label: 'Auditoria de transações', icone: 'escudo', perfis: ['ADMINISTRADOR', 'AUDITOR'] },
      { to: '/integridade', label: 'Histórico de integridade', icone: 'cadeia', perfis: ['ADMINISTRADOR', 'AUDITOR'] },
    ],
  },
  { secao: 'Relatórios', itens: [{ to: '/relatorios', label: 'Relatórios ambientais', icone: 'documento' }] },
  {
    secao: 'Administração',
    itens: [
      { to: '/empresas', label: 'Empresas', icone: 'loja', perfis: ['ADMINISTRADOR'] },
      { to: '/cadastros', label: 'Certificadoras e metodologias', icone: 'documento', perfis: ['ADMINISTRADOR'] },
      { to: '/usuarios', label: 'Usuários', icone: 'usuarios', perfis: ['ADMINISTRADOR'] },
    ],
  },
]
