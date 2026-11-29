# Necessidades da aplicação em relação ao banco (RASCUNHO)

> **Este não é o contrato oficial.** O contrato oficial será o `CONTRATO_BANCO_DE_DADOS.md`, elaborado pelo responsável de Banco de Dados junto com DER, modelo lógico, dicionário de dados e scripts SQL. Este rascunho apenas lista o que o protótipo atual usa, para servir de insumo à conversa. Após a entrega do contrato oficial, a aplicação será ajustada a ele (e não o contrário).

Este documento descreve **o que a API espera do banco**. A modelagem oficial (DER, 3FN, triggers, views, procedures, índices, privilégios, backup e monitoramento) é do responsável de Banco de Dados.

> **Histórico.** Este rascunho foi superado pelos scripts oficiais em `database/oficial/` e pelo [`MAPEAMENTO_INTEGRACAO.md`](MAPEAMENTO_INTEGRACAO.md); o schema provisório `init.sql` foi removido.

Se o schema oficial usar nomes diferentes, ajuste apenas `backend/app/models/` (mapeamento ORM); o restante da aplicação não precisa mudar.

## Conexão

- MySQL 8.0+, InnoDB, `utf8mb4` / `utf8mb4_unicode_ci`, horário em UTC.
- Conexão configurada por `DATABASE_HOST`, `DATABASE_PORT`, `DATABASE_NAME`, `DATABASE_USER` e `DATABASE_PASSWORD` (driver PyMySQL, `utf8mb4`). A API recusa o usuário `root`.
- Usuário da aplicação com privilégios mínimos: `SELECT, INSERT, UPDATE` em todas as tabelas; **sem** `DELETE`, `DROP`, `ALTER`, `TRIGGER` ou `SUPER`.

## Tabelas e colunas utilizadas

| Tabela | Colunas | Observações |
|---|---|---|
| `usuarios` | id, nome, email (único), senha_hash (bcrypt, 60+ chars), perfil (`ADMIN`/`VENDEDOR`/`COMPRADOR`/`AUDITOR`), ativo, criado_em | |
| `projetos` | id, nome, descricao, tipo, localizacao, metodologia, area_hectares, status (`ATIVO`/`INATIVO`), proprietario_id → usuarios, criado_em, atualizado_em | tipos: REFLORESTAMENTO, ENERGIA_RENOVAVEL, EFICIENCIA_ENERGETICA, CONSERVACAO_FLORESTAL, AGRICULTURA, RESIDUOS, OUTRO |
| `creditos` | id, codigo_serial (único), projeto_id, ano_referencia, toneladas_co2 DECIMAL(12,2) > 0, status (`PENDENTE`/`VALIDADO`/`REJEITADO`/`VENDIDO`), proprietario_id, preco_tonelada, a_venda, hash_registro CHAR(64), criado_em | colunas de geração e `hash_registro` são imutáveis |
| `validacoes` | id, credito_id (**único**), auditor_id, resultado (`APROVADO`/`REJEITADO`), parecer, hash_registro, criado_em | totalmente imutável |
| `transacoes` | id, codigo (único), credito_id (**único** — RF06), vendedor_id, comprador_id, toneladas_co2, preco_tonelada, valor_total, hash_registro, criado_em | totalmente imutável |
| `registros_hash` | id, entidade (`CREDITO`/`VALIDACAO`/`TRANSACAO`), entidade_id, hash_registro, hash_anterior, hash_atual (único), criado_em | `UNIQUE(entidade, entidade_id)`; totalmente imutável |
| `auditorias_hash` | id, executado_por, total_registros, registros_integros, divergencias, integro, detalhes JSON, criado_em | totalmente imutável |

## Regras que o banco deve garantir

1. **Imutabilidade (RNF01):** triggers `BEFORE UPDATE/DELETE` que bloqueiam alteração/exclusão de `validacoes`, `transacoes`, `registros_hash`, `auditorias_hash`, exclusão de `creditos` e alteração das colunas de geração de `creditos`.
2. **Venda única (RF06):** `UNIQUE(transacoes.credito_id)` e bloqueio de mudança de status/proprietário de crédito `VENDIDO`.
3. Os triggers devem sinalizar `SQLSTATE '45000'` (erro MySQL 1644). A API converte esse erro em **HTTP 409** com a mensagem do trigger.
4. A API grava `criado_em` sem frações de segundo (o valor participa do HASH); colunas `DATETIME` sem precisão fracionária.

## O que a aplicação faz (e o banco não precisa fazer)

- Cálculo dos HASHES SHA-256 e encadeamento (`registros_hash`).
- Bloqueio pessimista (`SELECT … FOR UPDATE`) do crédito durante a compra.
- Auditoria de integridade em código (RF07).

## Sugestões para views/procedures oficiais

Os relatórios atuais são consultas SQLAlchemy agregadas; podem ser trocados por views oficiais (ex.: `vw_co2_evitado_por_projeto`) sem alterar a resposta da API.
