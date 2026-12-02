# API REST

Base: `/api`. Documentação interativa (OpenAPI/Swagger): `/api/docs`. Autenticação: `Authorization: Bearer <token>`.
Contrato alinhado ao schema oficial (`database/oficial/01_schema_consolidado.sql` + `02_ajustes_aplicacao.sql`). Perfis: `ADMINISTRADOR`, `VENDEDOR`, `COMPRADOR`, `AUDITOR`, `CERTIFICADORA`. A autorização é sempre verificada no backend.

| Método | Rota | Perfis | Descrição |
|---|---|---|---|
| POST | `/auth/registrar` | público | Autocadastro de Vendedor/Comprador com empresa (criada `PENDENTE`) |
| POST | `/auth/login` | público | JWT + usuário (limite de tentativas) |
| POST | `/auth/logout` | autenticado | Encerra a sessão: revoga os tokens do usuário emitidos até agora (204) |
| GET | `/auth/me` | autenticado | Usuário atual |
| GET/POST, PATCH `/{id}` | `/usuarios` | Administrador | Usuários de qualquer perfil, com vínculo a empresa ou certificadora |
| GET/POST, PATCH `/{id}` | `/empresas` | Administrador | Empresas; `PATCH` ativa/desativa |
| GET | `/empresas/ativas` | autenticado | Empresas ativas (destino de transferências) |
| GET/POST, PATCH `/{id}` | `/certificadoras`, `/metodologias` | leitura: autenticado; escrita: Administrador | Cadastros de apoio |
| GET | `/projetos?meus&status&busca` | autenticado (visibilidade por perfil) | Listar projetos; `busca` trata `%` e `_` como texto |
| GET | `/projetos/{id}/historico` | quem vê o projeto | Linha do tempo (eventos do `log_auditoria` do projeto, monitoramentos e evidências) |
| GET | `/projetos/{id}/responsaveis` | Administrador, Vendedor dono | Vendedores ativos da empresa; troca via `PATCH {id_usuario_responsavel}` (qualquer situação) |
| GET/POST, PATCH `/{id}` | `/projetos` | escrita: Vendedor da empresa dona | Projeto, certificadora designada e metodologias (N:N) |
| POST | `/projetos/{id}/enviar` | Vendedor dono | `EM_ANALISE`/`REJEITADO` → `AGUARDANDO_CERTIFICACAO` |
| POST | `/projetos/{id}/certificacao` | Certificadora designada | Aprova (emite crédito inicial opcional) ou rejeita |
| POST | `/projetos/{id}/situacao` | Administrador | Suspender / reativar |
| GET/POST | `/projetos/{id}/monitoramentos` | escrita: Vendedor dono, projeto aprovado | Monitoramentos |
| POST | `/monitoramentos/{id}/registros` · `/concluir` | Vendedor dono | Registros de emissão/redução/remoção; conclusão |
| GET | `/monitoramentos/para-certificar` | Certificadora | Monitoramentos concluídos dos seus projetos |
| POST | `/monitoramentos/{id}/decisao` | Certificadora designada | Aprova (emite crédito se saldo líquido > 0) ou reprova |
| GET/POST | `/projetos/{id}/evidencias` | escrita: Vendedor dono | Evidências |
| GET | `/creditos?id_projeto&status&origem&situacao&disponiveis` · `/creditos/{id}` | autenticado | Créditos (lotes). `situacao` derivada: `PENDENTE_VALIDACAO`, `VALIDADO`, `REPROVADO`, `CANCELADO`; `disponiveis=true` = validado, não cancelado e com saldo livre |
| GET | `/creditos/{id}/resumo` | autenticado | Quantidades: emitido, disponível, bloqueado, anunciado, na emissora, com outras empresas, conferência (soma das carteiras ≤ emitido) |
| GET | `/creditos/{id}/movimentacoes` | autenticado | Emissão, validação, anúncios, transações (com HASH do ledger) e cancelamento. Administrador, Auditor e emissora veem tudo; demais empresas só as próprias transações |
| GET | `/creditos/{id}/carteiras` | Administrador, Auditor | Saldos do crédito por empresa |
| GET | `/carteira` | Vendedor/Comprador | Saldo da empresa por crédito |
| GET | `/ofertas?id_credito` · `/ofertas/minhas` | autenticado | Marketplace: anúncios ativos só de créditos `VALIDADO`, com `quantidade_em_pedidos` (compras pendentes) e `quantidade_livre` (restante − pedidos) |
| POST | `/ofertas` · `/ofertas/{id}/cancelar` | Vendedor (cancelar: Vendedor dono ou Administrador) | Anunciar (preço por tCO₂e, limitado ao saldo fora de outros anúncios) / retirar. Comprador não anuncia (403) |
| POST | `/transacoes/compras` | Comprador/Vendedor de empresa ativa | Pedido `PENDENTE`. Recusa: `preco_esperado` divergente (409 `PRECO_ALTERADO`), quantidade acima de `quantidade_livre` (400 `SALDO_INSUFICIENTE`). A mesma empresa pode ter vários pedidos pendentes no mesmo anúncio, limitados à quantidade livre. O anúncio fica travado (`FOR UPDATE`) enquanto o pedido é conferido e gravado |
| POST | `/transacoes/transferencias` | Vendedor/Comprador | Transferência `PENDENTE` |
| POST | `/transacoes/{id}/cancelar` | solicitante | Cancelar enquanto pendente |
| POST | `/transacoes/{id}/auditoria` | Auditor | Aprovar (conclui, move saldo, grava ledger) ou reprovar (cancela) |
| GET | `/validacoes/pendentes` | Auditor, Administrador | Créditos com saldo bloqueado aguardando validação |
| POST | `/creditos/{id}/validacao` | Auditor | `{aprovado, justificativa}`: aprovar libera o saldo; reprovar cancela o crédito |
| GET | `/validacoes?decisao=APROVADO\|REPROVADO` | Auditor, Administrador | Histórico de validações (a partir de `log_auditoria`) |
| GET | `/creditos/{id}/validacoes` | Auditor, Administrador, empresa emissora | Decisões sobre um crédito |
| GET | `/transacoes?status` · `/transacoes/{id}` | autenticado (escopo por perfil) | Listar / detalhar |
| GET | `/ledger` · `/ledger/transacoes/{id}` | Auditor, Administrador | Elos SHA-256 / verificação de uma transação |
| POST | `/ledger/verificar` | Auditor, Administrador | Auditoria da cadeia inteira (somente leitura; o resultado vai para o `log_auditoria`). Devolve `integro`, `primeira_quebra`, `resumo` por código, `divergencias` (código, registro, transação, esperado × encontrado, campos) e `eventos` (id, tipo, usuário, auditor, datas, hashes) |
| GET | `/ledger/auditorias` | Auditor, Administrador | Histórico das auditorias de HASH executadas |

Fora do site: `python -m app.auditoria_hash [--json] [--registrar]` (saída 0 = íntegra, 1 = inconsistências, 2 = erro). Códigos de inconsistência: `FORMATO_HASH`, `INICIO_DA_CADEIA`, `ENCADEAMENTO_QUEBRADO`, `HASH_DIVERGENTE`, `REFERENCIA_DIVERGENTE`, `TRANSACAO_NAO_CONCLUIDA`, `DADOS_DIVERGENTES`, `REGISTRO_DUPLICADO`, `DATA_FORA_DE_ORDEM`, `DATA_DIVERGENTE` (registrado_em × aprovação do Auditor, tolerância de 60 s) e `TRANSACAO_SEM_REGISTRO`.
| GET | `/logs` | Auditor, Administrador | `log_auditoria` |
| GET | `/api/health/pronto` | público | 200 com banco ok, 503 sem banco (pronta para atender) |
| GET | `/api/monitoramento` | Administrador | Métricas em memória por rota (chamadas, erros, mediana/p95/máx), banco e pool. Ver `docs/OPERACAO_MONITORAMENTO.md` |
| GET | `/dashboard` | autenticado | Indicadores globais: projetos (total, pendentes, aprovados, rejeitados), créditos (gerados, validados, disponíveis, em anúncios, comercializados — lotes e tCO₂e separados), transações e CO₂ evitado (só créditos validados) |
| GET | `/relatorios/ambiental` · `/relatorios/co2` · `/relatorios/co2.csv` | autenticado (projetos visíveis ao usuário) | Relatório com filtros `data_inicio`, `data_fim`, `id_projeto`, `tipo`, `status_projeto`, `id_empresa`, `id_certificadora`, `origem`, `situacao`: totais, por projeto, por mês, por tipo e medições dos monitoramentos. `co2` e o CSV trazem a visão por projeto. Período invertido → 400 `PERIODO_INVALIDO` |
| GET | `/api/health` (e `/health`) | público | Saúde da API e do banco (latência) |
| GET | `/api/health/banco` | ADMINISTRADOR | Diagnóstico da conexão: schema, privilégios, pool (veja `CONEXAO_BANCO.md`) |

## Códigos de erro

| Código | Situação |
|---|---|
| 400 | Regra de negócio (saldo insuficiente, empresa pendente, comprar o próprio anúncio…) |
| 401 | Token ausente, inválido, expirado, sessão encerrada por logout (`SESSAO_ENCERRADA`) ou usuário desativado |
| 403 | Perfil sem permissão ou recurso de outra empresa/certificadora |
| 404 | Recurso inexistente |
| 409 | Conflito: transação já auditada, preço alterado, ledger ocupado, bloqueio de trigger de imutabilidade |
| 422 | Dados de entrada inválidos (`codigo: DADOS_INVALIDOS`) |
| 429 | Excesso de tentativas de login |
| 503 | Banco indisponível |
