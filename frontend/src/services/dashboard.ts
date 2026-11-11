import { creditosService } from './creditos'
import { projetosService } from './projetos'
import { relatoriosService } from './relatorios'
import { montarIndicadores } from '../utils/indicadores'
import type { IndicadoresDashboard } from '../types'

/**
 * Ponto único de origem dos dados do dashboard. Hoje os dados vêm da API com o seed FICTÍCIO;
 * após a integração com o banco oficial, os mesmos endpoints passam a devolver dados reais
 * sem mudança na tela. Se a API passar a entregar os agregados prontos, troque apenas esta função.
 */
export async function carregarIndicadores(): Promise<IndicadoresDashboard> {
  const [dashboard, creditos, projetos] = await Promise.all([
    relatoriosService.dashboard(),
    creditosService.listar(),
    projetosService.listar(),
  ])
  return montarIndicadores(dashboard, creditos, projetos)
}
