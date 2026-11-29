import { MODO_DEMONSTRACAO } from '../../utils/ambiente'
import { Icone } from './Icone'

/** Aviso permanente de que os dados exibidos são fictícios (regras 9 e 14 do PROJECT_CONTEXT). */
export function AvisoDemonstrativo() {
  if (!MODO_DEMONSTRACAO) return null
  return (
    <div className="flex items-center gap-2 border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900 md:px-8">
      <Icone nome="info" className="h-4 w-4 shrink-0" />
      <p>
        <strong>Ambiente de demonstração.</strong> Os dados exibidos são <strong>fictícios</strong> (marcados com [FICTÍCIO]) e não representam resultados reais.
      </p>
    </div>
  )
}
