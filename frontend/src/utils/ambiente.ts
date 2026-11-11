/** Modo de demonstração: os dados exibidos vêm do seed fictício. Desative com VITE_MODO_DEMONSTRACAO=false. */
export const MODO_DEMONSTRACAO = import.meta.env.VITE_MODO_DEMONSTRACAO !== 'false'

/** Contas criadas pelo seed (`python -m app.seed`). Todas fictícias. */
export const CONTAS_DEMONSTRACAO = [
  { perfil: 'Administrador', email: 'admin@carbontrace.com', senha: 'Admin@12345' },
  { perfil: 'Vendedor', email: 'vendedor@demo.com', senha: 'Demo@1234' },
  { perfil: 'Comprador', email: 'comprador@demo.com', senha: 'Demo@1234' },
  { perfil: 'Auditor', email: 'auditor@demo.com', senha: 'Demo@1234' },
]
