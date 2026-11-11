# API REST

Base: `/api`. Documentação interativa (OpenAPI/Swagger): `/api/docs`. Autenticação: `Authorization: Bearer <token>`.

| Método | Rota | Perfis | Descrição |
|---|---|---|---|
| POST | `/auth/registrar` | público | Autocadastro (Vendedor ou Comprador) |
| POST | `/auth/login` | público | Retorna JWT e dados do usuário (limite de tentativas) |
| GET | `/auth/me` | autenticado | Usuário atual |
| GET/POST | `/usuarios` | Admin | Listar / criar usuário de qualquer perfil |
| PATCH | `/usuarios/{id}` | Admin | Alterar nome, perfil, ativar/desativar |
| GET | `/projetos?meus&tipo&status&busca` | autenticado | Listar projetos |
| GET | `/projetos/{id}` | autenticado | Detalhar |
| POST | `/projetos` | Vendedor, Admin | Criar |
| PATCH | `/projetos/{id}` | dono, Admin | Atualizar |
| DELETE | `/projetos/{id}` | dono, Admin | Inativar (exclusão lógica) |
| GET | `/creditos?status&projeto_id&a_venda&meus` | autenticado | Listar créditos |
| GET | `/creditos/{id}` · `/creditos/{id}/validacao` | autenticado | Detalhe / validação |
| POST | `/creditos` | Vendedor (dono do projeto), Admin | Registrar geração |
| POST | `/creditos/{id}/validar` | Auditor | Aprovar/rejeitar (`{"resultado": "APROVADO", "parecer": "..."}`) |
| POST | `/creditos/{id}/oferta` | proprietário | Ofertar (`{"preco_tonelada": "50.00"}`) |
| DELETE | `/creditos/{id}/oferta` | proprietário | Retirar oferta |
| POST | `/transacoes` | Comprador | Comprar (`{"credito_id": 1, "preco_tonelada": "50.00"}`; com `preco_tonelada` informado, preço divergente da oferta atual retorna 409) |
| GET | `/transacoes` · `/transacoes/{id}` | autenticado (escopo por perfil) | Listar / detalhar |
| POST | `/auditoria/hash` | Auditor, Admin | Executar auditoria completa |
| GET | `/auditoria/hash` · `/auditoria/hash/{id}` | Auditor, Admin | Histórico |
| GET | `/auditoria/cadeia` | Auditor, Admin | Últimos elos da cadeia |
| GET | `/auditoria/verificar/{CREDITO\|VALIDACAO\|TRANSACAO}/{id}` | autenticado | Verificar um registro |
| GET | `/relatorios/co2?ano_inicio&ano_fim&projeto_id&tipo&meus` | autenticado | Relatório de CO₂ evitado |
| GET | `/relatorios/co2.csv` | autenticado | Exportação CSV (`;`, UTF-8 com BOM) |
| GET | `/dashboard` | autenticado | Indicadores consolidados |
| GET | `/health` | público | Saúde da API e do banco |

## Códigos de erro

| Código | Situação |
|---|---|
| 400 | Regra de negócio (ex.: projeto inativo, comprar o próprio crédito) |
| 401 | Token ausente, inválido, expirado ou usuário desativado |
| 403 | Perfil sem permissão ou recurso de outro usuário |
| 404 | Recurso inexistente |
| 409 | Conflito: venda duplicada, crédito já validado, bloqueio de trigger de imutabilidade |
| 422 | Dados de entrada inválidos |
| 429 | Excesso de tentativas de login |
