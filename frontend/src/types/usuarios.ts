export type Perfil = 'ADMIN' | 'VENDEDOR' | 'COMPRADOR' | 'AUDITOR'

export interface Usuario {
  id: number
  nome: string
  email: string
  perfil: Perfil
  ativo: boolean
  criado_em?: string
}

export interface UsuarioResumo {
  id: number
  nome: string
  perfil: Perfil
}
