import { api } from './api'
import type { Perfil, Usuario } from '../types'

export interface RespostaLogin {
  access_token: string
  usuario: Usuario
}

export const authService = {
  login: (email: string, senha: string) => api.post<RespostaLogin>('/auth/login', { email, senha }),
  registrar: (dados: { nome: string; email: string; senha: string; perfil: Extract<Perfil, 'VENDEDOR' | 'COMPRADOR'> }) =>
    api.post<Usuario>('/auth/registrar', dados),
  usuarioAtual: () => api.get<Usuario>('/auth/me'),
}
