# CarbonTrace — Documentação técnica

> Documento consolidado do sistema efetivamente desenvolvido. Cada seção indica **Implementado**, **Planejado/pendente** ou
> **Fora do escopo**. Detalhes estão nos documentos citados em `docs/`. Dados de demonstração são fictícios (`[FICTÍCIO]`).

## 1. Objetivo do sistema

Plataforma acadêmica para gerenciar, rastrear e comercializar créditos de carbono: cadastro de usuários, empresas e
projetos ambientais, geração e validação de créditos, compra e venda, auditoria de integridade por HASH, relatórios de CO₂
evitado e dashboard, com segurança por perfis e rastreabilidade.

## 2. Requisitos funcionais

| RF | Descrição | Situação | Onde |
|---|---|---|---|
| RF01 | Cadastro de usuários | Implementado | `/api/auth/registrar`, `/api/usuarios` |
| RF02 | Gerenciamento de projetos ambientais | Implementado | `/api/projetos`, monitoramentos e evidências |
| RF03 | Geração de créditos | Implementado | emissão na certificação do projeto e na aprovação de monitoramento |
| RF04 | Compra, venda e transferência | Implementado | `/api/ofertas`, `/api/transacoes` |
| RF05 | Validação/auditoria | Implementado | Certificadora (técnica) + Auditor (créditos e transações) |
| RF06 | Venda única (sem duplicidade) | Implementado | travas, contagem de pedidos pendentes, CHECKs/UNIQUE/triggers |
| RF07 | Auditoria por HASH | Implementado | `historico_ledger`, `/api/ledger/*`, `python -m app.auditoria_hash` |
| RF08 | Relatórios de CO₂ | Implementado | `/api/relatorios/ambiental`, `/co2`, `/co2.csv` |
| RF09 | Dashboard | Implementado | `/api/dashboard` + tela com Recharts |

## 3. Requisitos não funcionais

| RNF | Descrição | Situação |
|---|---|---|
| RNF01 | Imutabilidade de registros históricos | Implementado (triggers do banco + API converte em 409) |
| RNF02 | Segurança (JWT, bcrypt, RBAC, cabeçalhos, CORS, CSP) | Implementado; HTTPS pendente (sem hospedagem) |
| RNF03 | Hospedagem em nuvem (OCI) | **Fora do escopo** por decisão do Diego; arquivos antigos mantidos só como referência |
| RNF04 | Desempenho e concorrência | Implementado (pool, travas, testes de concorrência) |
| RNF05 | Rastreabilidade | Implementado (`log_auditoria`, ledger, histórico por projeto e por crédito) |

## 4. Arquitetura

```text
React (frontend, Nginx)  →  FastAPI (backend, /api)  →  MySQL (schema oficial)
```

- O frontend nunca acessa o MySQL; toda operação passa pela API.
- Backend em camadas: `routes` (HTTP, permissões) → `services` (regras, transações) → `repositories`/`models` (SQLAlchemy).
- Detalhes: `docs/arquitetura.md`, `docs/CONEXAO_BANCO.md`.

## 5. Tecnologias

| Camada | Tecnologia |
|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, React Router 6, Recharts; servido por Nginx |
| Backend | Python 3.12, FastAPI 0.162, Starlette 1.7, SQLAlchemy 2.0, PyMySQL, Pydantic 2, PyJWT 2.15, bcrypt |
| Banco | MySQL 8 (schema oficial do responsável pelo banco) |
| Testes | pytest com MySQL real, ESLint, TypeScript, GitHub Actions |
| Execução | Docker e Docker Compose |

## 6. Estrutura de diretórios

```text
backend/app/        main.py, config/, core/ (banco, logs, monitoramento, hashing, erros), auth/, models/,
                    repositories/, schemas/, services/, routes/, seed.py, auditoria_hash.py, verificar_restauracao.py
backend/tests/      testes de integração e segurança (pytest + MySQL)
frontend/src/       pages/, layouts/, components/, services/ (cliente da API), hooks/, types/, utils/, assets/
database/oficial/   carbontrace.sql (original intacto), 01_schema_consolidado.sql, 02_ajustes_aplicacao.sql
database/local/     usuário de aplicação da cópia local
docs/               documentação técnica
tests/              smoke test entre serviços
```

## 7. Funcionamento do frontend — Implementado

- SPA React; rotas protegidas por perfil (a interface só esconde; quem decide é o backend).
- `services/api.ts` centraliza as chamadas, o token (`localStorage`) e as mensagens de erro.
- Telas: login/cadastro, dashboard, projetos (cadastro, detalhes, monitoramentos, evidências, histórico), créditos e
  carteira, marketplace, transações (compras/vendas), certificação, auditoria, integridade (HASH), relatórios, empresas,
  usuários e cadastros.

## 8. Funcionamento do backend — Implementado

- FastAPI com validação Pydantic, erros padronizados (`detail` + `codigo`), transações SQLAlchemy por requisição.
- Rotas por recurso em `backend/app/routes`; regras em `backend/app/services`. Lista de rotas: `docs/api.md`.

## 9. Autenticação e autorização — Implementado

- Login com JWT (HS256, 60 min, `sid` ligado ao registro de login), senha com bcrypt, limite de tentativas.
- Logout no servidor (`LOGOUT` em `log_auditoria` revoga os tokens anteriores).
- Cinco perfis: Administrador, Vendedor, Comprador, Auditor, Certificadora. Perfil sempre lido do banco.
- Matriz de permissões: `docs/AUTENTICACAO_PERMISSOES.md`.

## 10. Integração com MySQL

- **Implementado:** pool com `pool_pre_ping`, usuário de aplicação com privilégios mínimos (root recusado), diagnóstico
  `/api/health/banco`, tradução de erros do MySQL. Ajustes autorizados em `02_ajustes_aplicacao.sql`. Nenhuma tabela,
  coluna ou view criada além do schema autorizado.
- **Pendente:** conexão com o **banco oficial** do responsável pelo banco (feita até agora na cópia local fictícia
  com o mesmo schema). Passos em `docs/CONEXAO_BANCO.md`, seção "Ligar ao banco oficial".

## 11. Fluxo de projetos — Implementado

Vendedor cadastra (EM_ANALISE) → envia (AGUARDANDO_CERTIFICACAO) → Certificadora designada aprova ou rejeita →
Administrador pode suspender/reativar. Visibilidade: Administrador e Auditor veem tudo; demais, os próprios e os
aprovados/suspensos. Monitoramentos com medições (`registro_emissao`) e evidências por link.

## 12. Geração e validação de créditos — Implementado

1. Certificadora aprova o projeto (quantidade inicial) ou um monitoramento (saldo líquido: reduções + remoções − emissões).
2. O crédito nasce com o saldo **bloqueado** e entra na fila do Auditor (situação `PENDENTE_VALIDACAO`).
3. Auditor aprova (saldo liberado, `VALIDADO`) ou reprova (crédito cancelado), sempre com justificativa em `log_auditoria`.
4. Só crédito validado pode ser anunciado, comprado, transferido ou ter transação concluída.

## 13. Compra e venda — Implementado

Só o **Vendedor** anuncia. Comprador ou Vendedor de empresa ativa faz o pedido (PENDENTE) → Auditor aprova (move o saldo,
reduz o anúncio e grava o ledger, numa única transação) ou reprova (cancela). Transferências seguem o mesmo fluxo.

## 14. Prevenção de vendas duplicadas — Implementado

- Pedido: trava o anúncio (`FOR UPDATE`), desconta os pedidos pendentes e recusa um 2º pedido pendente da mesma empresa.
- Conclusão: trava transação, anúncio, crédito e carteiras; só conclui transação ainda PENDENTE.
- Banco: CHECKs de saldo e anúncio, `UNIQUE (id_transacao, id_credito)` e triggers de imutabilidade.

## 15. Verificação de HASH — Implementado

`hash_atual = SHA-256(hash_anterior + JSON canônico)` por transação concluída (padrão aprovado pelo Diego). A auditoria
recalcula a cadeia, compara com o banco, confere a sequência e a data e devolve um relatório com códigos e registros
envolvidos. É uma cadeia de hashes para rastreabilidade, não uma blockchain distribuída. Limitação: só transações entram
na cadeia (`historico_ledger.id_transacao` obrigatório).

## 16. Relatórios e dashboard — Implementado

CO₂ evitado = tCO₂e dos créditos validados e não cancelados. Lotes, tCO₂e e R$ sempre separados. Filtros por período,
projeto, tipo, situação, empresa, certificadora e origem. Critérios: `docs/criterios-co2.md`; conferência com SQL direto:
`docs/CONFERENCIA_RELATORIOS.md`.

## 17. Segurança — Implementado (com pendências)

bcrypt, JWT validado (`exp`, `sid`, algoritmo fixo), RBAC no backend, consultas parametrizadas (testado contra SQL
Injection), CORS restrito, cabeçalhos de segurança e CSP no Nginx, CSV sem fórmulas, logs sem dados sensíveis, segredos
obrigatórios em produção, documentação da API desligada em produção, dependências do backend atualizadas.
**Pendentes:** HTTPS; token em `localStorage`; 2 alertas do dnspython sem versão corrigida e 2 do React Router 6 (risco
baixo). Ver `docs/RELATORIO_TESTES.md`.

## 18. Docker — Implementado

`docker-compose.yml` (desenvolvimento: MySQL local, backend, frontend). Backend com usuário não root e `HEALTHCHECK`;
frontend com build multi-stage e Nginx.

## 19. Oracle Cloud — Fora do escopo

Por decisão do Diego, o projeto não será publicado na OCI. `docker-compose.oci.yml` e `docs/deploy-oci.md` são de uma
etapa anterior, não foram usados e não cobrem TLS com o banco nem HTTPS.

## 20. Monitoramento — Implementado

Logs JSON, erros com identificador da requisição, `X-Response-Time`, `/api/health`, `/api/health/pronto`,
`/api/monitoramento` (métricas em memória por rota e do banco). Ver `docs/OPERACAO_MONITORAMENTO.md`.

## 21. Backup e recuperação

- **Responsável pelo banco:** backup e restauração do MySQL (documentação dele).
- **Aplicação (implementado):** 503 durante a queda, reconexão automática, health "pronto", validação pós-restauração
  (`python -m app.verificar_restauracao`) e checklist em `docs/OPERACAO_MONITORAMENTO.md`.

## 22. Testes realizados

Última execução completa: **237 testes passaram, 0 falhas** (backend, MySQL local isolado `carbontrace_test`, dados fictícios, 16/11/2026).
Uma execução anterior no mesmo dia teve 1 falha intermitente em teste de HASH, corrigida no próprio teste (ver `docs/RELATORIO_TESTES.md`, "Atualização (Prompt 16)"). Frontend: lint, tipagem e build sem erros. CI no GitHub Actions (backend e frontend) no PR #1. Tabela por requisito:
`docs/RELATORIO_TESTES.md` (revisão do Prompt 13, 229 testes; depois dela entraram os 8 de `test_operacao.py`).
Nenhum teste foi executado contra o banco oficial.

## 23. Limitações conhecidas

- Banco oficial ainda não conectado; tudo validado na cópia local fictícia.
- Sem HTTPS e sem hospedagem pública.
- Evidências são links (`caminho_arquivo`), sem upload de arquivos.
- Só transações entram na cadeia de HASH.
- Métricas de monitoramento em memória (zeram ao reiniciar); limite de tentativas de login em memória (1 worker).
- Administrador inicial não é criado se o banco estiver fora no primeiro start (criado no start seguinte).
- `quantidade_bloqueada` também representa "aguardando validação" (avisar o responsável pelo banco).

## 24. Instalação e execução

Pré-requisitos: Docker e Docker Compose (ou Python 3.12, Node 20 e MySQL 8).

```bash
cp .env.example .env            # preencher; nunca versionar o .env
docker compose up -d --build    # MySQL local, API em :8000, site em :8080
docker compose exec backend python -m app.seed   # dados fictícios de demonstração
```

Desenvolvimento e testes: ver `README.md` (seções "Executando em modo desenvolvimento" e "Testes e verificações").
Rotinas: `python -m app.auditoria_hash`, `python -m app.verificar_restauracao`.
