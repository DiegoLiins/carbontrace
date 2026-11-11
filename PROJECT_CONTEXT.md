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
├── database/          artefatos do banco (hoje apenas o schema PROVISÓRIO init.sql)
├── docs/              documentação técnica
├── tests/             testes entre serviços (smoke test do ambiente Docker)
├── .env.example  .gitignore  README.md  PROJECT_CONTEXT.md  docker-compose.yml
```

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
| `database/init.sql` | **Provisório.** Foi criado antes da definição destas regras, apenas para o protótipo rodar e os testes executarem. Não é o banco oficial. | Substituir pelos scripts oficiais assim que entregues (regras 1 e 2). Não evoluir este arquivo sem autorização. |
| `docs/contrato-integracao.md` | **Rascunho** do que a aplicação precisa do banco, não é o contrato oficial. | Substituir/alinhar com `CONTRATO_BANCO_DE_DADOS.md`. |
| Padrão de HASH (`backend/app/core/hashing.py`) | **Provisório** (SHA-256 sobre JSON canônico + encadeamento). Ainda não foi acordado com o responsável pelo banco. | Definir algoritmo, campos e formato em conjunto (regra 8) e ajustar o código. |
| Dados de demonstração (`backend/app/seed.py`) | Nomes de usuários e projetos marcados com `[FICTÍCIO]`. | Remover após integração com dados reais (regra 14). |
| Critérios de CO₂ evitado | Documentados em `docs/criterios-co2.md` (critério provisório da aplicação). | Validar os critérios com a equipe. |
| Testes automatizados | O usuário administrativo é usado **apenas** para criar/destruir o banco isolado `carbontrace_test` e simular adulterações. A API, inclusive nos testes, conecta com usuário restrito (`SELECT, INSERT, UPDATE`). | Nenhuma. |
| Observabilidade da API (regra 13) | Apenas `GET /api/health` e logs do Uvicorn. | Pendente: métricas/tempo de resposta e integração com dados de desempenho do banco. |
| Reconexão (regra 12) | Pool com `pool_pre_ping` e `pool_recycle`; erros de banco retornam HTTP 500 genérico, sem detalhes internos. | Pendente: teste de queda/recuperação do banco. |
| Deploy na OCI (regra 11) | Preparado (`docker-compose.oci.yml`, `docs/deploy-oci.md`), **não executado**. | Depende de aprovação e de credenciais. |
