# Critérios de cálculo de CO₂ evitado e dos indicadores

> Critérios da aplicação sobre o schema oficial (`database/oficial/01_schema_consolidado.sql`). Não há fatores de conversão,
> linha de base nem descontos de permanência ou vazamento: as quantidades são as registradas e certificadas.
> Implementação: `backend/app/services/relatorios.py`. Conferência com SQL direto: `docs/CONFERENCIA_RELATORIOS.md`.

## Unidades

| Unidade | O que é | Onde vem |
|---|---|---|
| **crédito (lote)** | Um registro de `credito`, emitido na aprovação do projeto ou de um monitoramento | contagem de `credito.id_credito` |
| **tCO₂e** | Toneladas de CO₂ equivalente | `credito.quantidade_tco2e`, `item_transacao.quantidade`, `carteira_credito.quantidade_disponivel`, `registro_emissao.quantidade_tco2e` (DECIMAL 15,4) |
| **R$** | Valor de vendas | `item_transacao.quantidade × item_transacao.preco_unitario` (preço por tCO₂e) |

**1 crédito não é 1 tCO₂e.** As telas mostram a contagem de lotes e a soma de toneladas separadamente, sempre com a unidade.

## Situação do crédito (derivada, Prompt 09)

| Situação | Regra |
|---|---|
| Aguardando validação | não cancelado e sem decisão do Auditor em `log_auditoria` |
| **Validado** | não cancelado e com `APROVAR_CREDITO` em `log_auditoria` |
| Reprovado | com `REPROVAR_CREDITO` em `log_auditoria` (o crédito é cancelado) |
| Cancelado | `credito.status = 'CANCELADO'` sem reprovação |

## Indicadores do dashboard (`GET /api/dashboard`)

| Indicador | Unidade | Regra |
|---|---|---|
| Total de projetos | projetos | todos os registros de `projeto` |
| Projetos pendentes | projetos | `status` em `EM_ANALISE` ou `AGUARDANDO_CERTIFICACAO` |
| Projetos aprovados | projetos | `status = 'APROVADO'` (suspensos aparecem à parte) |
| Projetos rejeitados | projetos | `status = 'REJEITADO'` |
| Créditos gerados | lotes / tCO₂e | todos os créditos emitidos, em qualquer situação |
| Créditos disponíveis | lotes / tCO₂e | créditos **validados** com saldo livre (`quantidade_disponivel > 0`) em alguma carteira; tCO₂e = soma desse saldo |
| Em anúncios | tCO₂e | `oferta.quantidade_restante` de anúncios `ATIVA` de créditos validados |
| Créditos comercializados | lotes / tCO₂e / R$ | itens de transações `COMPRA_VENDA` `CONCLUIDA`; transferências não contam |
| Transações | transações | todos os registros de `transacao`, separados por status |
| **CO₂ evitado** | tCO₂e | soma de `quantidade_tco2e` dos créditos **validados** |

- Uma venda transfere saldo entre carteiras e não cria toneladas: o CO₂ evitado de um crédito vendido é contado uma vez.
- Créditos aguardando validação, reprovados ou cancelados **não** entram no CO₂ evitado.

## Relatórios (`GET /api/relatorios/ambiental`, `/relatorios/co2`, `/relatorios/co2.csv`)

Filtros: período (`data_inicio`, `data_fim`), projeto, tipo e situação do projeto, empresa, certificadora, origem e situação do crédito.

- Período: créditos pela `credito.data_emissao`; vendas pela `transacao.data_transacao`; medições pela `registro_emissao.data_registro`.
- Visões: por projeto, por mês (`AAAA-MM`), por tipo de projeto e medições dos monitoramentos.
- Cada usuário vê só os projetos que já pode ver (Prompt 07).

## Medições dos monitoramentos (só consulta)

Somas de `registro_emissao` por tipo (`EMISSAO`, `REDUCAO`, `REMOCAO`) dos monitoramentos `APROVADO`, e o saldo líquido
(reduções + remoções − emissões). É a base do crédito emitido na aprovação do monitoramento, mas **não** é somada ao CO₂
evitado, que considera só os créditos validados.

## Views

O schema oficial não tem views. Os relatórios usam consultas SQL sobre as tabelas existentes; nenhuma view foi criada.
