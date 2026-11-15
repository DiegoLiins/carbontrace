/** Modo de demonstração: os dados exibidos vêm do seed fictício. Desative com VITE_MODO_DEMONSTRACAO=false. */
export const MODO_DEMONSTRACAO = import.meta.env.VITE_MODO_DEMONSTRACAO !== 'false'

/** Contas criadas pelo seed (`python -m app.seed`). Todas fictícias; o administrador não é exposto. */
export const CONTAS_DEMONSTRACAO = [
  { perfil: 'Vendedor', email: 'vendedor@demo.com', senha: 'Demo@1234' },
  { perfil: 'Comprador', email: 'comprador@demo.com', senha: 'Demo@1234' },
  { perfil: 'Auditor', email: 'auditor@demo.com', senha: 'Demo@1234' },
  { perfil: 'Certificadora', email: 'certificadora@demo.com', senha: 'Demo@1234' },
]
