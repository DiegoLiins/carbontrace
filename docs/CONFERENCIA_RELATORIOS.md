# Conferência dos indicadores e relatórios com o banco

Cada indicador do dashboard foi recalculado com SQL escrito à mão, sem passar pelo ORM, e comparado com a resposta da API.
As consultas estão em `backend/tests/sql_conferencia.py` e são executadas pelos testes `backend/tests/test_relatorios.py`
(dashboard, relatório por projeto em 4 períodos, filtros e CSV).

## Consultas

```sql
-- VALIDADO = não cancelado e com aprovação do Auditor registrada
--   c.status <> 'CANCELADO' AND EXISTS (SELECT 1 FROM log_auditoria l WHERE l.entidade = 'credito'
--     AND l.acao = 'APROVAR_CREDITO' AND CAST(l.id_registro_afetado AS UNSIGNED) = c.id_credito)
SELECT COUNT(*) FROM projeto;                                                                -- total de projetos
SELECT COUNT(*) FROM projeto WHERE status IN ('EM_ANALISE', 'AGUARDANDO_CERTIFICACAO');      -- pendentes
SELECT COUNT(*) FROM projeto WHERE status = 'APROVADO';                                      -- aprovados
SELECT COUNT(*) FROM projeto WHERE status = 'REJEITADO';                                     -- rejeitados
SELECT COUNT(*), SUM(quantidade_tco2e) FROM credito;                                         -- créditos gerados
SELECT COUNT(*), SUM(c.quantidade_tco2e) FROM credito c WHERE <VALIDADO>;                    -- validados = CO₂ evitado
SELECT COUNT(DISTINCT c.id_credito), SUM(cc.quantidade_disponivel)
  FROM credito c JOIN carteira_credito cc ON cc.id_credito = c.id_credito
 WHERE cc.quantidade_disponivel > 0 AND <VALIDADO>;                                          -- disponíveis
SELECT COUNT(DISTINCT i.id_credito), SUM(i.quantidade), SUM(i.quantidade * i.preco_unitario)
  FROM item_transacao i JOIN transacao t ON t.id_transacao = i.id_transacao
 WHERE t.status = 'CONCLUIDA' AND t.tipo = 'COMPRA_VENDA';                                   -- comercializados
SELECT COUNT(*) FROM transacao;                                                              -- transações
```

## Resultado na cópia local com dados fictícios (`[FICTÍCIO]`)

Executado em 2026-11-16 contra o banco `carbontrace` local, comparando o SQL acima com `GET /api/dashboard` (auditor demo):

| Indicador | SQL direto | API | Resultado |
|---|---|---|---|
| Total de projetos | 3 | 3 | igual |
| Projetos pendentes | 1 | 1 | igual |
| Projetos aprovados | 2 | 2 | igual |
| Projetos rejeitados | 0 | 0 | igual |
| Créditos gerados | 3 lotes / 910 tCO₂e | 3 / 910 | igual |
| Créditos validados (CO₂ evitado) | 2 lotes / 800 tCO₂e | 2 / 800 | igual |
| Créditos disponíveis | 2 lotes / 800 tCO₂e | 2 / 800 | igual |
| Créditos comercializados | 1 lote / 50 tCO₂e / R$ 2.250,00 | 1 / 50 / 2.250,00 | igual |
| Transações (total) | 2 | 2 | igual |
| Transações concluídas | 1 | 1 | igual |

Os 110 tCO₂e de diferença entre gerado e validado são do crédito de monitoramento que aguarda o Auditor; antes do Prompt 12
eles entravam no CO₂ evitado. Os números são de dados fictícios e não representam projetos reais.

Para repetir no banco oficial, execute as mesmas consultas com um usuário de leitura e compare com o dashboard.

## Conferência da tela

Na mesma data, a tela Dashboard (auditor demo) mostrou 3 projetos, 1 pendente, 2 aprovados, 0 rejeitados; 3 lotes e
910,00 tCO₂e gerados; 2 lotes e 800,00 tCO₂e disponíveis; 1 lote, 50,00 tCO₂e e R$ 2.250,00 comercializados;
2 transações; e 800,00 tCO₂e de CO₂ evitado. Todos os valores são iguais aos da tabela acima. A tela Relatórios, sem filtros,
mostrou os mesmos totais e, por projeto, 610,00 tCO₂e gerados e 500,00 tCO₂e validados no Reflorestamento Serra do Mar.
