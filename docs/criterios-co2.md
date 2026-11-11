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

- `backend/app/routes/relatorios.py` (`gerar_relatorio`) e `backend/app/routes/dashboard.py`.
- Teste: `backend/tests/test_fluxo.py` (verifica os totais após validação, rejeição e venda).

## Indicadores do dashboard

Implementação: `frontend/src/utils/indicadores.ts` (`montarIndicadores`), alimentado por `frontend/src/services/dashboard.ts` com `GET /dashboard`, `GET /creditos` e `GET /projetos`.

### Créditos × toneladas de CO₂e

- **Crédito** = um lote registrado por um projeto para um ano de referência (`creditos`), com quantidade própria em `toneladas_co2`.
- **tCO₂e** = soma de `toneladas_co2` dos créditos considerados.
- Na plataforma, **1 crédito não é 1 tCO₂e**. Por isso, o dashboard mostra separadamente a contagem de créditos e a soma de toneladas, e os gráficos de distribuição permitem alternar entre as duas unidades.

### Definições

| Indicador | Unidade | Regra |
|---|---|---|
| Total de projetos | projetos | Todos os projetos cadastrados (ativos e inativos) |
| Projetos aguardando validação | projetos | Projetos com ao menos um crédito `PENDENTE` (**derivado**, ver pendência) |
| Projetos aprovados | projetos | Projetos com ao menos um crédito `VALIDADO` ou `VENDIDO` (**derivado**) |
| Créditos gerados | créditos / tCO₂e | Todos os créditos registrados, em qualquer status |
| Créditos disponíveis | créditos / tCO₂e | Créditos `VALIDADO` com oferta ativa no marketplace (`a_venda`) |
| Créditos comercializados | créditos / tCO₂e | Créditos `VENDIDO` |
| Transações | vendas | Total de registros em `transacoes`; cada venda corresponde a um crédito |
| CO₂ evitado | tCO₂e | Soma dos créditos `VALIDADO` ou `VENDIDO` (mesma regra dos relatórios) |
| Evolução mensal | créditos / tCO₂e | Agrupamento pela data de registro do crédito e da transação (`AAAA-MM`, UTC) |
| Funil | tCO₂e | Registradas = geradas − rejeitadas; validadas = CO₂ evitado; comercializadas = vendidas |

- Não há fatores de conversão, linha de base nem descontos de permanência/vazamento. As quantidades são as declaradas e aprovadas.
- Um projeto pode estar ao mesmo tempo em "aguardando validação" e em "aprovado", se tiver créditos nos dois estados.

### Pendência

O modelo atual não tem validação de **projetos**, só de créditos. Os indicadores de projetos aguardando validação ou aprovados são derivados dos créditos. Se o projeto precisar de um status próprio de validação, isso depende do responsável pelo banco (regra 17 do `PROJECT_CONTEXT.md`).

### Escalabilidade

No protótipo, a agregação é feita no navegador sobre a lista de créditos. Com volume real, o recomendado é a API entregar os agregados prontos. A troca fica restrita a `services/dashboard.ts`, sem alteração na tela.
