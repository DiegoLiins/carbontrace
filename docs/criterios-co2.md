# Critérios de cálculo de CO₂ evitado (provisórios)

> Critérios adotados pela aplicação no protótipo. Devem ser validados pela equipe e alinhados ao contrato do banco de dados antes de serem considerados definitivos.

## Unidade

- Toda quantidade é expressa em **toneladas de CO₂ equivalente (tCO₂e)**, com 2 casas decimais.
- A aplicação **não aplica fatores de conversão**: a quantidade de cada crédito é a declarada pelo vendedor no registro de geração (`creditos.toneladas_co2`), conforme a metodologia informada no projeto (`projetos.metodologia`).

## O que conta como CO₂ evitado

| Status do crédito | Entra em "toneladas evitadas"? | Entra em "toneladas vendidas"? |
|---|:-:|:-:|
| `PENDENTE` (aguardando auditor) | Não | Não |
| `REJEITADO` pelo auditor | Não | Não |
| `VALIDADO` | **Sim** | Não |
| `VENDIDO` | **Sim** | **Sim** |

- **Toneladas evitadas** = soma de `toneladas_co2` dos créditos `VALIDADO` ou `VENDIDO`.
- **Toneladas vendidas** = soma de `toneladas_co2` dos créditos `VENDIDO`.
- **Créditos validados** = quantidade de créditos `VALIDADO` ou `VENDIDO`.
- Uma venda transfere a propriedade do crédito, mas não cria novas toneladas: o crédito vendido é contado uma única vez.

## Agrupamentos e filtros

- Por projeto, por ano de referência (`creditos.ano_referencia`) e por tipo de projeto.
- Filtros: intervalo de anos, projeto, tipo de projeto e "somente meus projetos".

## Implementação

- `backend/app/routers/relatorios.py` (`gerar_relatorio`) e `backend/app/routers/dashboard.py`.
- Teste: `backend/tests/test_fluxo.py` (verifica os totais após validação, rejeição e venda).
