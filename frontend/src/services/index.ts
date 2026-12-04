import { api, qs } from './api'
import type {
  AuditoriaLedger, Carteira, FiltrosRelatorio, RelatorioAmbiental, Certificadora, Credito, Dashboard, EloLedger, Empresa, EventoProjeto, Evidencia, LinhaRelatorio, Log, Metodologia, Monitoramento,
  Oferta, Pagina, Perfil, Projeto, ProjetoEntrada, ProjetoResumo, StatusProjeto, Transacao, Usuario, UsuarioResumo, ValidacaoCredito, Verificacao,
  VerificacaoTransacao,
  Movimentacao, ResumoCredito, PainelSimposio, VerificacaoPublica,
} from '../types'

export interface RespostaLogin { access_token: string; usuario: Usuario }
export interface DadosRegistro {
  nome: string; cpf: string; email: string; senha: string; perfil: Extract<Perfil, 'VENDEDOR' | 'COMPRADOR'>
  empresa: { razao_social: string; nome_fantasia?: string; cnpj: string; email?: string }
}

export const authService = {
  login: (email: string, senha: string) => api.post<RespostaLogin>('/auth/login', { email, senha }),
  registrar: (dados: DadosRegistro) => api.post<Usuario>('/auth/registrar', dados),
  usuarioAtual: () => api.get<Usuario>('/auth/me'),
  logout: () => api.post<void>('/auth/logout'),
  avaliadorAtivo: () => api.get<{ ativo: boolean; dominio: string }>('/auth/avaliador'),
  entrarAvaliador: (login: string, senha: string) => api.post<RespostaLogin>('/auth/avaliador', { login, senha }),
}

export const usuariosService = {
  listar: (perfil?: Perfil) => api.get<Usuario[]>(`/usuarios${qs({ perfil })}`),
  criar: (dados: Record<string, unknown>) => api.post<Usuario>('/usuarios', dados),
  atualizar: (id: number, dados: Record<string, unknown>) => api.patch<Usuario>(`/usuarios/${id}`, dados),
}

export const organizacoesService = {
  empresas: (status?: string) => api.get<Empresa[]>(`/empresas${qs({ status_empresa: status })}`),
  empresasAtivas: () => api.get<Empresa[]>('/empresas/ativas'),
  criarEmpresa: (dados: Record<string, unknown>) => api.post<Empresa>('/empresas', dados),
  atualizarEmpresa: (id: number, dados: Record<string, unknown>) => api.patch<Empresa>(`/empresas/${id}`, dados),
  certificadoras: (ativas = false) => api.get<Certificadora[]>(`/certificadoras${qs({ ativas })}`),
  criarCertificadora: (dados: Record<string, unknown>) => api.post<Certificadora>('/certificadoras', dados),
  atualizarCertificadora: (id: number, dados: Record<string, unknown>) => api.patch<Certificadora>(`/certificadoras/${id}`, dados),
  metodologias: (ativas = false) => api.get<Metodologia[]>(`/metodologias${qs({ ativas })}`),
  criarMetodologia: (dados: Record<string, unknown>) => api.post<Metodologia>('/metodologias', dados),
  atualizarMetodologia: (id: number, dados: Record<string, unknown>) => api.patch<Metodologia>(`/metodologias/${id}`, dados),
}

export const projetosService = {
  listar: (f: { meus?: boolean; status?: StatusProjeto | ''; busca?: string } = {}) => api.get<ProjetoResumo[]>(`/projetos${qs(f)}`),
  obter: (id: number) => api.get<Projeto>(`/projetos/${id}`),
  criar: (dados: ProjetoEntrada) => api.post<Projeto>('/projetos', dados),
  atualizar: (id: number, dados: Partial<ProjetoEntrada> & { id_usuario_responsavel?: number }) => api.patch<Projeto>(`/projetos/${id}`, dados),
  historico: (id: number) => api.get<EventoProjeto[]>(`/projetos/${id}/historico`),
  responsaveis: (id: number) => api.get<UsuarioResumo[]>(`/projetos/${id}/responsaveis`),
  enviar: (id: number) => api.post<Projeto>(`/projetos/${id}/enviar`),
  decidir: (id: number, dados: { aprovado: boolean; parecer?: string; quantidade_creditos?: string | null }) =>
    api.post<Projeto>(`/projetos/${id}/certificacao`, dados),
  situacao: (id: number, status: StatusProjeto) => api.post<Projeto>(`/projetos/${id}/situacao`, { status }),
  monitoramentos: (id: number) => api.get<Monitoramento[]>(`/projetos/${id}/monitoramentos`),
  criarMonitoramento: (id: number, dados: { periodo_inicio: string; periodo_fim: string; descricao?: string }) =>
    api.post<Monitoramento>(`/projetos/${id}/monitoramentos`, dados),
  paraCertificar: () => api.get<Monitoramento[]>('/monitoramentos/para-certificar'),
  adicionarRegistro: (id: number, dados: { tipo: string; quantidade_tco2e: string; data_registro: string; descricao?: string }) =>
    api.post<Monitoramento>(`/monitoramentos/${id}/registros`, dados),
  concluirMonitoramento: (id: number) => api.post<Monitoramento>(`/monitoramentos/${id}/concluir`),
  decidirMonitoramento: (id: number, dados: { aprovado: boolean; detalhamento?: string }) =>
    api.post<{ monitoramento: Monitoramento; credito: Credito | null }>(`/monitoramentos/${id}/decisao`, dados),
  evidencias: (id: number) => api.get<Evidencia[]>(`/projetos/${id}/evidencias`),
  adicionarEvidencia: (id: number, dados: Record<string, unknown>) => api.post<Evidencia>(`/projetos/${id}/evidencias`, dados),
}

export const creditosService = {
  listar: (f: { id_projeto?: number; status?: string; origem?: string; situacao?: string; disponiveis?: boolean } = {}) =>
    api.get<Credito[]>(`/creditos${qs(f)}`),
  obter: (id: number) => api.get<Credito>(`/creditos/${id}`),
  resumo: (id: number) => api.get<ResumoCredito>(`/creditos/${id}/resumo`),
  movimentacoes: (id: number) => api.get<Movimentacao[]>(`/creditos/${id}/movimentacoes`),
  carteirasDoCredito: (id: number) => api.get<Carteira[]>(`/creditos/${id}/carteiras`),
  cancelar: (id: number) => api.post<Credito>(`/creditos/${id}/cancelar`),
  carteira: () => api.get<Carteira[]>('/carteira'),
  ofertas: (id_credito?: number) => api.get<Oferta[]>(`/ofertas${qs({ id_credito })}`),
  minhasOfertas: () => api.get<Oferta[]>('/ofertas/minhas'),
  criarOferta: (dados: { id_credito: number; quantidade: string; preco_tco2e: string }) => api.post<Oferta>('/ofertas', dados),
  cancelarOferta: (id: number) => api.post<Oferta>(`/ofertas/${id}/cancelar`),
}

export const transacoesService = {
  listar: (status?: string, papel?: 'compras' | 'vendas') => api.get<Transacao[]>(`/transacoes${qs({ status, papel })}`),
  obter: (id: number) => api.get<Transacao>(`/transacoes/${id}`),
  comprar: (dados: { id_oferta: number; quantidade: string; preco_esperado: string }) => api.post<Transacao>('/transacoes/compras', dados),
  transferir: (dados: { id_credito: number; id_empresa_destino: number; quantidade: string; descricao?: string }) =>
    api.post<Transacao>('/transacoes/transferencias', dados),
  cancelar: (id: number) => api.post<Transacao>(`/transacoes/${id}/cancelar`),
  auditar: (id: number, dados: { resultado: 'APROVADA' | 'REPROVADA'; parecer: string }) => api.post<Transacao>(`/transacoes/${id}/auditoria`, dados),
}

export const auditoriaService = {
  ledger: (pagina = 1, tamanho = 20) => api.get<Pagina<EloLedger>>(`/ledger${qs({ pagina, tamanho })}`),
  verificar: () => api.post<Verificacao>('/ledger/verificar'),
  auditorias: () => api.get<AuditoriaLedger[]>('/ledger/auditorias'),
  verificarTransacao: (id: number) => api.get<VerificacaoTransacao>(`/ledger/transacoes/${id}`),
  logs: (pagina = 1, acao?: string) => api.get<Pagina<Log>>(`/logs${qs({ pagina, acao })}`),
}

export const validacaoService = {
  pendentes: () => api.get<Credito[]>('/validacoes/pendentes'),
  decidir: (id: number, dados: { aprovado: boolean; justificativa: string }) => api.post<Credito>(`/creditos/${id}/validacao`, dados),
  historico: (decisao?: 'APROVADO' | 'REPROVADO') => api.get<ValidacaoCredito[]>(`/validacoes${qs({ decisao })}`),
  doCredito: (id: number) => api.get<ValidacaoCredito[]>(`/creditos/${id}/validacoes`),
}

export const relatoriosService = {
  dashboard: () => api.get<Dashboard>('/dashboard'),
  co2: (f: FiltrosRelatorio = {}) => api.get<LinhaRelatorio[]>(`/relatorios/co2${qs({ ...f })}`),
  ambiental: (f: FiltrosRelatorio = {}) => api.get<RelatorioAmbiental>(`/relatorios/ambiental${qs({ ...f })}`),
  baixarCsv: (f: FiltrosRelatorio = {}) => api.download(`/relatorios/co2.csv${qs({ ...f })}`, 'relatorio-co2.csv'),
}

export const simposioService = {
  verificar: (hash: string) => api.get<VerificacaoPublica>(`/verificar/${hash}`),
  painel: () => api.get<PainelSimposio>('/painel/simposio'),
}
