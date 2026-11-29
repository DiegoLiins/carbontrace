# CarbonTrace — Contexto do Projeto e Regras Permanentes

Este arquivo fixa as regras que valem em **todas** as etapas do desenvolvimento. Qualquer pessoa (ou agente) que trabalhe no repositório deve lê-lo antes de começar.

## Objetivo

O CarbonTrace é uma plataforma acadêmica voltada ao mercado de carbono e à comercialização de créditos ambientais: cadastro de usuários, gerenciamento de projetos ambientais, geração e validação de créditos, compra e venda, auditoria de integridade por HASH, relatórios ambientais e dashboard.

## Requisitos funcionais

| Código | Requisito |
|---|---|
| RF01 | Cadastrar usuários e definir os perfis Administrador, Vendedor, Comprador e Auditor |
| RF02 | Cadastrar projetos contribuintes para a redução de carbono |
| RF03 | Registrar a geração de créditos por projeto |
| RF04 | Registrar transações de compra e venda de créditos |
| RF05 | Permitir a validação dos créditos pelo auditor |
| RF06 | Impedir vendas do mesmo crédito mais de uma vez |
| RF07 | Verificar a integridade de HASH a partir de auditoria em código |
| RF08 | Gerar relatórios de toneladas de CO₂ evitadas |
| RF09 | Disponibilizar um dashboard |

## Requisitos não funcionais

| Código | Requisito |
|---|---|
| RNF01 | Imutabilidade com triggers que bloqueiam alteração e exclusão de registros protegidos no banco |
| RNF02 | Segurança com perfis e autorizações |
| RNF03 | Hospedagem do banco de dados e da API na Oracle Cloud |
| RNF04 | Backup e recuperação do banco de dados |
| RNF05 | Monitoramento de desempenho das consultas |

## Arquitetura

```
React (frontend)  →  FastAPI (backend)  →  MySQL (banco)  →  Oracle Cloud Infrastructure
```

O frontend nunca acessa o MySQL; toda operação passa pela API (`/api`).

## Tecnologias

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Recharts, npm.
- **Backend:** Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy, PyMySQL, pydantic-settings/python-dotenv, bcrypt, PyJWT.
- **Banco:** MySQL 8 (modelagem pelo responsável pelo banco).
- **Infraestrutura:** Docker, Docker Compose, Git, GitHub (Actions), Oracle Cloud Infrastructure.

## Estrutura de diretórios

```
carbontrace/
├── frontend/          React + TS (src/assets, components, pages, layouts, hooks, services, types, utils)
├── backend/
│   ├── app/           config, core, routes, schemas, services, repositories, models, main.py
│   ├── tests/         testes de integração e segurança (pytest + MySQL)
│   └── requirements.txt
├── database/          artefatos do banco (scripts oficiais em database/oficial/)
├── docs/              documentação técnica
├── tests/             testes entre serviços (smoke test do ambiente Docker)
├── .env.example  .gitignore  README.md  PROJECT_CONTEXT.md  docker-compose.yml
```

## Arquitetura técnica

> **Situação:** aplicada (etapa de preparação da integração). Onde ainda houver pendência, ela está indicada na tabela. Nada aqui cria ou altera tabelas, colunas, migrations ou outras estruturas de banco.

### Backend (FastAPI) — camadas

```
HTTP → routes → services → repositories → models (ORM) → MySQL
          ↘ schemas (entrada/saída)   ↘ auth (identidade e permissões)
```

| Pasta (`backend/app/`) | Responsabilidade | Não deve |
|---|---|---|
| `routes/` | Um arquivo por recurso. Declara rota, `response_model`, status HTTP, dependências de autenticação/perfil e chama **um** serviço | Conter regra de negócio, consultas SQL ou `commit` *(aplicado em auth, usuários, projetos, créditos e transações; relatórios, dashboard e auditoria ainda têm consultas de leitura nas rotas)* |
| `schemas/` | Contratos Pydantic de entrada/saída e validação de dados recebidos | Acessar banco |
| `services/` | Regras de negócio (RF02–RF09), fronteira transacional (`commit`/`rollback`), concorrência (`FOR UPDATE`), cadeia de HASH. Lança erros de domínio | Conhecer `Request`/`HTTPException` |
| `repositories/` | Consultas SQLAlchemy reutilizáveis (buscar, listar com filtros, bloquear) | Decidir regra de negócio ou fazer `commit` |
| `models/` | Mapeamento ORM do schema **fornecido pelo responsável pelo banco** (oficial + ajustes autorizados) | Definir estrutura nova de banco |
| `auth/` | Hash de senha (bcrypt), JWT, `usuario_atual`, `exigir_perfis`, revogação por logout (ver `docs/AUTENTICACAO_PERMISSOES.md`) | — |
| `config/` | `Settings` lidas de variáveis de ambiente / `.env` | Conter credenciais reais |
| `core/` | Infraestrutura transversal: sessão do banco, erros e handlers, HASH canônico, logging | Regra de negócio |

### Frontend (React + TypeScript)

| Pasta (`frontend/src/`) | Responsabilidade |
|---|---|
| `pages/` | Uma tela por rota; compõe componentes e usa hooks/serviços. Não chama `fetch` diretamente |
| `components/` | `components/ui/`: componentes visuais reutilizáveis, sem acesso à API (botões, cartões, tabelas, badges, modais, abas, ícones, HASH, aviso de demonstração). `components/<domínio>/`: componentes de negócio reutilizados por várias telas (ex.: modais de crédito), que usam serviços |
| `layouts/` | Estrutura das telas (menu lateral por perfil, cabeçalho) |
| `services/` | Único ponto de acesso HTTP: `api.ts` (cliente base, token, erros) e um módulo por domínio (`auth`, `usuarios`, `projetos`, `creditos`, `transacoes`, `auditoria`, `relatorios`) |
| `hooks/` | Estado e efeitos reutilizáveis (`useAuth`, `useApi`) |
| `types/` | Tipos espelhando os schemas da API, um arquivo por domínio, reexportados por `index.ts` |
| `utils/` | Funções puras (formatação de moeda, datas, rótulos) |

### Telas e navegação por perfil

| Tela | Rota | Perfis no menu |
|---|---|---|
| Login | `/login` | público |
| Cadastro (autocadastro Vendedor/Comprador + empresa) | `/registrar` | público |
| Dashboard | `/` | todos |
| Listagem de projetos | `/projetos` | todos |
| Cadastro / edição de projeto | `/projetos/novo`, `/projetos/:id/editar` | Vendedor |
| Detalhes do projeto (monitoramentos, créditos, evidências) | `/projetos/:id` | todos |
| Créditos e carteira da empresa | `/creditos` | todos |
| Detalhes do crédito (anúncios, anunciar, transferir) | `/creditos/:id` | todos |
| Marketplace: vitrine em cartões (compra só para Comprador e Vendedor) | `/mercado` | Administrador, Vendedor, Comprador |
| Finalizar compra | `/comprar/:id` | Comprador, Vendedor |
| Minhas compras e comprovante (HASH do ledger, imprimir/PDF) | `/minhas-compras`, `/minhas-compras/:id` | Comprador, Vendedor |
| Histórico de transações | `/transacoes` | todos (escopo definido pelo backend) |
| Certificação de projetos e monitoramentos | `/certificacao` | Certificadora |

Validação de créditos (Prompt 08): crédito nasce com saldo em `carteira_credito.quantidade_bloqueada`; só o Auditor aprova (libera) ou reprova (cancela), com justificativa gravada em `log_auditoria` (imutável por trigger). Sem mudança de schema.

Gerenciamento de créditos (Prompt 09): a situação é derivada, sem novo status no banco. VALIDADO só com `APROVAR_CREDITO` registrado em `log_auditoria`; crédito sem decisão (inclusive inserido direto no banco) é PENDENTE_VALIDACAO, vai para a fila do Auditor e fica fora do mercado. Anunciar, comprar, transferir e concluir transação exigem crédito validado. `credito.status` segue o ENUM oficial; `VENDIDO` só quando nenhum saldo resta na emissora, nunca por venda parcial. Quantidades atuais vêm de `carteira_credito`; o histórico de movimentações combina `oferta`, `transacao`/`item_transacao`, `historico_ledger` e `log_auditoria`.

Dashboard por perfil: Administrador vê o painel geral da plataforma (e empresas pendentes); Comprador vê as próprias compras e o Marketplace; Vendedor vê projetos, saldo, anúncios e vendas da empresa; Auditor vê créditos para validar, compras para auditar e a última verificação do HASH; Certificadora vê os projetos aguardando decisão. Só usa endpoints existentes; os gráficos gerais seguem em Relatórios.

Área de compras: o Marketplace (`/mercado`) mostra os anúncios em cartões (projeto, tipo, padrão/certificadora, local, preço por tCO₂e, disponível) com filtros; a finalização cria o pedido PENDENTE pelo mesmo `POST /api/transacoes/compras`. `/minhas-compras` mostra o andamento (Pedido enviado → Em auditoria → Concluída/Cancelada/Reprovada), permite cancelar o pedido pendente e abre o comprovante, que traz o HASH (`GET /api/ledger/transacoes/{id}`) e o botão “Conferir integridade”. O Dashboard do Comprador soma compras concluídas, tCO₂e compensadas e valor investido. Não há pagamento real: a compra é concluída pela aprovação do Auditor. Sem mudança no banco: só os schemas de resposta passaram a incluir `projeto` (localização e certificadora) nos itens da transação.

Marketplace (Prompt 10): só o perfil VENDEDOR anuncia e cancela anúncios (Comprador compra e transfere). O marketplace lista só créditos VALIDADO. O pedido trava o anúncio (`FOR UPDATE`, após encerrar o snapshot) e desconta os pedidos PENDENTES: a soma dos pedidos nunca passa de `quantidade_restante`, e cada empresa tem no máximo um pedido pendente por anúncio (`PEDIDO_DUPLICADO`). Nada é gravado em carteira no pedido; o saldo só muda na aprovação do Auditor, em uma única transação (rollback total em falha). CHECKs, `uk_item_transacao_credito` e triggers do banco são a última barreira.

Auditoria de HASH (Prompt 11): padrão inalterado (SHA-256 de `hash_anterior` + JSON canônico). `ledger.auditar` só lê; `verificar_cadeia` grava apenas o resumo em `log_auditoria` (`VERIFICAR_LEDGER`). Inconsistências têm código, registro, transação e esperado × encontrado. `registrado_em` é conferido contra a data da aprovação em `auditoria_transacao`. CLI: `python -m app.auditoria_hash`. Cadeia de hashes para rastreabilidade, não blockchain distribuída; só transações entram no ledger (`id_transacao` obrigatório).

Operação (Prompt 15): logs JSON (`LOG_FORMAT`), erro inesperado → 500 `ERRO_INTERNO` com `id_requisicao`, `X-Response-Time`, métricas em memória por rota em `GET /api/monitoramento` (Administrador), queda/volta do banco detectadas (`app/core/monitoramento.py`), `GET /api/health/pronto` (503 sem banco) e `python -m app.verificar_restauracao`. Detalhes em `docs/OPERACAO_MONITORAMENTO.md`. OCI fora do escopo.

Visibilidade de projetos: Administrador e Auditor veem todos; Vendedor/Comprador veem os da própria empresa e os `APROVADO`/`SUSPENSO`; Certificadora vê os designados e os `APROVADO`/`SUSPENSO` (detalhe em `docs/AUTENTICACAO_PERMISSOES.md`).
| Auditoria: validação de créditos (saldo bloqueado até a decisão), transações pendentes e histórico de validações | `/auditoria` | Administrador (consulta), Auditor |
| Histórico de integridade (ledger SHA-256) | `/integridade` | Administrador, Auditor |
| Relatórios ambientais | `/relatorios` | todos |
| Empresas | `/empresas` | Administrador |
| Certificadoras e metodologias | `/cadastros` | Administrador |
| Gerenciamento de usuários | `/usuarios` | Administrador |

- O menu e o bloqueio de rotas no frontend são **apenas navegação**: não são mecanismo de segurança. Cada operação é autorizada no backend.
- Dashboard: os totais vêm prontos de `GET /api/dashboard` (tipo `Dashboard` em `types/index.ts`). Créditos (lotes) e tCO₂e são exibidos separadamente. Premissas em `docs/criterios-co2.md`.
- Relatórios (Prompt 12): `GET /api/relatorios/ambiental` com filtros (período, projeto, tipo, situação do projeto, empresa, certificadora, origem, situação do crédito) e visões por projeto, mês, tipo e medições. CO₂ evitado = tCO₂e de créditos VALIDADO (não cancelados); medições de `registro_emissao` só para consulta. Sem views no schema: consultas SQL sobre as tabelas. Conferência SQL × API em `backend/tests/sql_conferencia.py` e `docs/CONFERENCIA_RELATORIOS.md`.
- Modo de demonstração (`VITE_MODO_DEMONSTRACAO`, padrão ativo): aviso permanente de dados fictícios no topo das telas e contas fictícias na tela de login. Os dados vêm da API com o seed `[FICTÍCIO]`; o frontend não contém dados próprios.

### Padrões de nomenclatura

- **Idioma:** termos de domínio, mensagens e documentação em português sem abreviações (`credito`, `transacao`, `proprietario_id`). Termos técnicos consagrados podem ficar em inglês (`router`, `token`, `hook`).
- **Python:** módulos e funções em `snake_case`, classes em `PascalCase`, constantes em `UPPER_SNAKE_CASE`. Arquivos por domínio no plural, com o mesmo nome em `routes/`, `services/`, `repositories/` e `schemas/` (ex.: `creditos.py`).
- **Schemas:** `<Entidade>Criacao`, `<Entidade>Atualizacao`, `<Entidade>Out`, `<Entidade>Resumo`.
- **Serviços/repositórios:** verbos no infinitivo (`gerar_credito`, `validar_credito`, `buscar_por_id`, `listar`).
- **TypeScript:** componentes, páginas e layouts em `PascalCase.tsx`; hooks `useAlgo.ts`; serviços, utils e tipos em `camelCase.ts`; tipos/interfaces em `PascalCase`.
- **Variáveis de ambiente:** `UPPER_SNAKE_CASE`, documentadas no `.env.example`.

### Organização das rotas

- Prefixo `/api`, sem versionamento enquanto houver um único cliente; `/health` fica fora do prefixo.
- Recursos no plural (`/projetos`, `/creditos`, `/transacoes`); identificador no caminho (`/creditos/{credito_id}`); filtros em query string.
- Ações de negócio como sub-recurso com `POST` (`/creditos/{id}/validar`, `/creditos/{id}/oferta`).
- Status HTTP: `200` leitura/alteração, `201` criação, `204` sem corpo, `400` regra violada, `401` não autenticado, `403` sem permissão, `404` não encontrado, `409` conflito (venda duplicada, trigger de imutabilidade, preço alterado), `422` validação, `429` limite de login, `503` banco indisponível, `500` erro inesperado.
- Toda rota protegida declara a autenticação e o perfil exigido por dependência (`exigir_perfis`). Regras de "dono do recurso" ficam no serviço.

### Tratamento de erros

- Corpo de erro padronizado: `{"detail": "<mensagem em português>", "codigo": "<CODIGO_ESTAVEL>"}`. O campo `detail` é mantido para compatibilidade com o frontend.
- Serviços lançam exceções de domínio de `core/erros.py`: `NaoEncontrado` (404), `AcessoNegado` (403), `RegraViolada` (400), `Conflito` (409). Um handler global as converte em HTTP.
- Erros do banco: trigger (`SQLSTATE 45000`/1644) → 409; `IntegrityError` → 409; banco indisponível (erros de conexão MySQL, senha recusada) ou pool esgotado → 503; usuário do banco sem privilégio → 500 `PERMISSAO_BANCO`; demais → 500 com log, sem detalhes internos na resposta. Conexão, pool, privilégios mínimos e logs: `docs/CONEXAO_BANCO.md`.
- Frontend: `services/api.ts` converte respostas em `ApiError(status, mensagem)`; `401` encerra a sessão; páginas exibem a mensagem do `detail`.

### Documentação

- Rotas com `tags`, `summary` e `response_model`, para que o OpenAPI (`/api/docs`) seja a referência viva. `docs/api.md` resume perfis e regras.
- Funções de serviço que implementam requisito indicam o código na docstring (ex.: `"""RF05 — ..."""`).
- Decisões técnicas registradas neste arquivo; README só com comandos efetivamente testados.
- Testes: `backend/tests/test_<domínio>.py` (pytest + MySQL); `tests/` na raiz para testes entre serviços.

## Divisão de responsabilidades

- **Aplicação (Diego):** ambiente, repositório, frontend, backend, autenticação/autorização, integração com MySQL, projetos, créditos, compra e venda, auditoria de HASH em código, dashboard, relatórios, testes, Docker, hospedagem da API na OCI e documentação técnica.
- **Banco de dados (outro integrante):** modelagem e implementação manual do MySQL, DER, modelo lógico, 3FN, tabelas e relacionamentos, chaves, triggers de imutabilidade, prevenção de vendas duplicadas no banco, armazenamento de HASH, views, procedures, índices, privilégios, backup e recuperação, monitoramento de consultas, hospedagem do banco na OCI e contrato de integração.

## Regras permanentes

1. **Responsabilidade pelo banco de dados.** O MySQL é desenvolvido manualmente por outro integrante. Não criar, alterar ou excluir tabelas, colunas, relacionamentos, triggers, procedures, views ou migrations sem autorização expressa.
2. **Contrato de integração.** Antes da integração definitiva, aguardar DER, modelo lógico, dicionário de dados, scripts SQL e `CONTRATO_BANCO_DE_DADOS.md`. Usar exclusivamente a estrutura documentada e aprovada.
3. **Arquitetura.** Toda persistência passa pelo backend FastAPI. O frontend nunca acessa o MySQL diretamente.
4. **Autenticação e autorização.** Perfis Administrador, Vendedor, Comprador e Auditor. Permissões verificadas no backend; a interface não é a única barreira.
5. **Projetos e créditos.** Créditos com origem rastreável. Apenas créditos que atendam às regras de validação podem ser comercializados.
6. **Prevenção de vendas duplicadas.** Respeitar os mecanismos de integridade do banco e considerar concorrência, disponibilidade e consistência transacional.
7. **Imutabilidade.** Registros imutáveis não podem ser alterados ou excluídos indevidamente. O backend respeita as triggers do responsável pelo MySQL.
8. **Auditoria por HASH.** Verificação em código, com algoritmo, campos e formato definidos **em conjunto com o responsável pelo banco**. Não inventar padrão independente.
9. **Relatórios e dashboard.** Após a integração, usar dados reais do MySQL. Dados demonstrativos identificados como fictícios. Critérios de cálculo de CO₂ evitado documentados.
10. **Segurança.** Sem senhas em texto puro; sem credenciais publicadas; sem usuário `root` na conexão da aplicação; permissões validadas no backend; rotas e operações protegidas; entrada de usuários tratada; configuração por variáveis de ambiente.
11. **Oracle Cloud.** API preparada para a OCI. Implantação do banco em conjunto com o responsável pelo MySQL. Nenhuma operação paga ou irreversível sem aprovação.
12. **Backup e recuperação.** Respeitar a estratégia de backup do banco. Aplicação preparada para indisponibilidade, reconexão e validação após recuperação.
13. **Monitoramento.** Observabilidade da API e integração das informações de desempenho do banco fornecidas pelo responsável pelo MySQL.
14. **Dados de demonstração.** Podem ser usados na prototipação, mas devem ser substituídos por dados reais após a integração. Nunca apresentar dados demonstrativos como resultados reais.
15. **Desenvolvimento por etapas.** Não avançar automaticamente. Ao final de cada etapa apresentar: o que foi implementado; arquivos criados/modificados; dependências instaladas; decisões técnicas; testes realizados; resultados; problemas encontrados; pendências; próximo passo recomendado. Aguardar aprovação antes de avançar.
16. **Documentação.** Manter `README.md`, `PROJECT_CONTEXT.md` e demais documentos atualizados. Não afirmar que um requisito foi concluído sem evidências.
17. **Limites técnicos.** Se um requisito depender de alteração no banco ou não puder ser atendido pela aplicação, explicar o motivo e solicitar alinhamento com o responsável. Não inventar estruturas para contornar limitações.
18. **Objetivo final.** Aplicação funcional, segura, integrada ao MySQL e preparada para hospedagem na OCI, atendendo aos requisitos funcionais e não funcionais.

## Situação atual em relação às regras

| Item | Situação | Ação necessária |
|---|---|---|
| Banco local | Criado com `database/oficial/01_schema_consolidado.sql` + `02_ajustes_aplicacao.sql` (o original `carbontrace.sql` fica intacto). O schema provisório `init.sql` foi removido. | Conectar ao banco oficial real só após aprovação, com usuário restrito (sem `root`). |
| `docs/contrato-integracao.md` | **Rascunho** do que a aplicação precisa do banco, não é o contrato oficial. | Substituir/alinhar com `CONTRATO_BANCO_DE_DADOS.md`. |
| Padrão de HASH (`backend/app/core/hashing.py`) | SHA-256 de `hash_anterior` + JSON canônico da transação concluída, gravado em `historico_ledger` (aprovado pelo Diego). | Nenhuma. |
| Dados de demonstração (`backend/app/seed.py`) | Nomes de usuários e projetos marcados com `[FICTÍCIO]`. | Remover após integração com dados reais (regra 14). |
| Critérios de CO₂ evitado | Documentados em `docs/criterios-co2.md` (critério provisório da aplicação). | Validar os critérios com a equipe. |
| Testes automatizados | O usuário administrativo é usado **apenas** para criar/destruir o banco isolado `carbontrace_test` e simular adulterações. A API, inclusive nos testes, conecta com usuário restrito (`SELECT, INSERT, UPDATE`). | Nenhuma. |
| Observabilidade da API (regra 13) | Apenas `GET /api/health` e logs do Uvicorn. | Pendente: métricas/tempo de resposta e integração com dados de desempenho do banco. |
| Reconexão (regra 12) | Pool com `pool_pre_ping` e `pool_recycle`; erros de banco retornam HTTP 500 genérico, sem detalhes internos. | Pendente: teste de queda/recuperação do banco. |
| Deploy na OCI (regra 11) | Preparado (`docker-compose.oci.yml`, `docs/deploy-oci.md`), **não executado**. | Depende de aprovação e de credenciais. |
