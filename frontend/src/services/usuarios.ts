import { api, qs } from './api'
import type { Perfil, Usuario } from '../types'

export interface UsuarioCriacao {
  nome: string
  email: string
  senha: string
  perfil: Perfil
}

export const usuariosService = {
  listar: (perfil?: Perfil) => api.get<Usuario[]>(`/usuarios${qs({ perfil })}`),
  criar: (dados: UsuarioCriacao) => api.post<Usuario>('/usuarios', dados),
  atualizar: (id: number, dados: Partial<Pick<Usuario, 'nome' | 'perfil' | 'ativo'>>) => api.patch<Usuario>(`/usuarios/${id}`, dados),
}
