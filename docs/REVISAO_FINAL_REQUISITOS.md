# Revisão final dos requisitos (Prompt 17)

Comparação do sistema com os requisitos do `PROJECT_CONTEXT.md`. Um requisito só é **Atendido** quando há implementação
no backend **e** teste automático executado com sucesso. Ambiente da execução: backend contra MySQL 8 local (`carbontrace_test`, dados fictícios), 16/11/2026; frontend com lint, tipagem e build sem erros (Prompt 16).
Resultado da execução: **237 de 237 testes aprovados, 0 falhas** (`pytest`, junit em evidência local). Contagens por arquivo: `aprovados/total`.

**Legenda:** Atendido · Parcial (parte depende de outro integrante ou não foi feita) · Não atendido.

> Observação: RF01 e o `PROJECT_CONTEXT.md` citam **quatro** perfis (Administrador, Vendedor, Comprador e Auditor). O
> sistema tem **cinco**: a **Certificadora** foi acrescentada com autorização (ajuste em `02_ajustes_aplicacao.sql`)
> para a análise técnica dos projetos. Os quatro perfis pedidos existem e foram testados.

## Requisitos funcionais

| ID | Descrição | Local da implementação | Arquivos relacionados | Teste realizado | Resultado | Evidência | Pendência |
|---|---|---|---|---|---|---|---|
| RF01 | Cadastrar usuários e definir os perfis | `POST /api/auth/registrar`, `/api/usuarios` (Administrador cria e altera perfil) | `services/autenticacao.py`, `services/usuarios.py`, `auth/deps.py`, `routes/auth.py`, `routes/usuarios.py`, `pages/Registro.tsx`, `pages/Usuarios.tsx` | autocadastro só Vendedor/Comprador, duplicidade de e-mail/CPF/CNPJ, senha fraca, admin inicial, matriz de acesso de cada rota × 5 perfis + sem login, perfil lido do banco, usuário não se promove | Atendido | `test_auth_seguranca.py` (22/22), `test_perfis.py` (52/52) | Diferença de 4 → 5 perfis (acima) |
| RF02 | Cadastrar projetos | `/api/projetos` (Vendedor), envio para certificação, decisão da Certificadora, monitoramentos, evidências, responsáveis, histórico | `services/projetos.py`, `routes/projetos.py`, `pages/Projetos.tsx`, `ProjetoDetalhes.tsx`, `ProjetoFormulario.tsx`, `Certificacao.tsx` | cadastro válido e inválido, referências, campos de controle ignorados, só Vendedor, visibilidade por situação, filtros/busca, monitoramento, evidências, troca de responsável, histórico | Atendido | `test_projetos.py` (28/28) | Evidência é link (sem upload) |
| RF03 | Registrar a geração de créditos por projeto | emissão na aprovação do projeto e de monitoramento (saldo líquido); `GET /api/creditos` com origem, situação, resumo e movimentações | `services/projetos.py` (emissão), `services/creditos.py`, `services/movimentacoes.py`, `routes/creditos.py`, `pages/Creditos.tsx`, `CreditoDetalhes.tsx` | crédito na carteira após aprovação, saldo líquido do monitoramento, monitoramento sem saldo não gera crédito, situação derivada, resumo, movimentações | Atendido | `test_creditos.py` (11/11), `test_fluxo.py` (14/14) | — |
| RF04 | Registrar transações de compra e venda | anúncio (só Vendedor), pedido PENDENTE, conclusão pelo Auditor movendo saldo e gravando ledger; transferências; histórico compras/vendas | `services/transacoes.py`, `routes/creditos.py`, `routes/transacoes.py`, `pages/Mercado.tsx`, `pages/Transacoes.tsx` | compra válida, compras inválidas (sem login, perfil, empresa pendente, quantidade, preço alterado, próprio anúncio), pendente não move saldo, aprovação/reprovação, transferência, rollback | Atendido | `test_marketplace.py` (11/11), `test_fluxo.py` | — |
| RF05 | Validação dos créditos pelo auditor | `POST /api/creditos/{id}/validacao`, `GET /api/validacoes/pendentes` (Auditor aprova/reprova com justificativa em `log_auditoria`); Auditor também audita transações | `services/validacao.py`, `routes/auditoria.py`, `pages/Auditoria.tsx` | crédito nasce bloqueado, só Auditor valida, auditor da mesma empresa/inativo não valida, decisão única, decisões simultâneas, decisão imutável, pendente fora do mercado | Atendido | `test_validacao.py` (26/26) | — |
| RF06 | Impedir vendas do mesmo crédito mais de uma vez | trava de anúncio (`FOR UPDATE`), pedidos pendentes descontados, pedido duplicado recusado, conclusão só de PENDENTE; CHECKs, UNIQUE e triggers do banco | `services/transacoes.py`, `database/oficial/02_ajustes_aplicacao.sql` | aprovações simultâneas da mesma transação, pedidos simultâneos, clique duplo, pedidos acima do anúncio, banco barra saldo negativo/item duplicado/alteração de concluída | Atendido | `test_concorrencia.py` (3/3), `test_marketplace.py` | — |
| RF07 | Verificar a integridade de HASH em código | `historico_ledger` (SHA-256 encadeado), `POST /api/ledger/verificar`, relatório com códigos, `python -m app.auditoria_hash` | `services/ledger.py`, `core/hashing.py`, `auditoria_hash.py`, `routes/auditoria.py`, `pages/Integridade.tsx` | cadeia íntegra, somente leitura, 9 adulterações controladas (dados, hash, hash anterior, início, formato, data, apagado, referência, forjado), por transação, CLI, ledger em aprovações paralelas | Atendido | `test_auditoria_hash.py` (14/14), `test_imutabilidade_hash.py` (14/14) | Só transações entram na cadeia |
| RF08 | Relatórios de toneladas de CO₂ evitadas | `/api/relatorios/ambiental`, `/co2`, `/co2.csv` com filtros e visões | `services/relatorios.py`, `routes/relatorios.py`, `pages/Relatorios.tsx`, `docs/criterios-co2.md` | relatório por projeto e período × SQL direto, filtros, visibilidade, período inválido, CSV com filtros e sem fórmulas | Atendido | `test_relatorios.py` (9/9), `docs/CONFERENCIA_RELATORIOS.md` | Conferir com o banco oficial |
| RF09 | Dashboard | `GET /api/dashboard` (consultas no MySQL) + tela com gráficos | `services/relatorios.py`, `pages/Dashboard.tsx` | cada indicador × SQL direto, valores esperados de cenário controlado | Atendido | `test_relatorios.py`, `test_fluxo.py::test_dashboard_e_relatorio` | — |

## Requisitos não funcionais

| ID | Descrição | Local da implementação | Arquivos relacionados | Teste realizado | Resultado | Evidência | Pendência |
|---|---|---|---|---|---|---|---|
| RNF01 | Imutabilidade com triggers | 10 triggers do schema oficial (`transacao`, `item_transacao`, `historico_ledger`, `auditoria_transacao`, `log_auditoria`: UPDATE e DELETE); API converte o bloqueio em 409 `REGISTRO_IMUTAVEL`; usuário da aplicação sem DELETE | `01_schema_consolidado.sql`, `02_ajustes_aplicacao.sql`, `main.py` | UPDATE/DELETE em cada tabela protegida, transação pendente pode mudar de status, API 409, usuário da aplicação não apaga histórico, decisão do Auditor imutável | Atendido | `test_imutabilidade_hash.py`, `test_conexao.py` (12/12), `test_validacao.py` | Confirmar triggers no banco oficial (`/api/health/banco`) |
| RNF02 | Segurança com perfis e autorizações | JWT + bcrypt, `exigir_perfis`, regras de dono no serviço, logout no servidor, limite de login, CORS, cabeçalhos/CSP, segredos obrigatórios em produção | `auth/`, `config/settings.py`, `main.py`, `frontend/nginx.conf` | matriz de acesso, acesso indevido, tokens (expirado, outra chave, sem `exp`, `alg=none`, adulterado), SQL Injection, CORS, sem senha nas respostas, erro sem detalhes, repositório sem segredos, docs desligada em produção | Atendido (com pendências) | `test_seguranca_revisao.py` (14/14), `test_perfis.py`, `test_auth_seguranca.py`, `docs/RELATORIO_TESTES.md` | Sem HTTPS; token em `localStorage`; dnspython (2) e React Router 6 (2) risco baixo |
| RNF03 | Hospedagem do banco e da API na Oracle Cloud | — (por decisão do Diego, o projeto não será publicado na OCI) | `docker-compose.oci.yml`, `docs/deploy-oci.md` (etapa anterior, não usados) | nenhum | **Não atendido** | — | Requisito precisa ser removido/ajustado na documentação acadêmica ou implantado |
| RNF04 | Backup e recuperação do banco | Aplicação: 503 na queda, reconexão automática, `/api/health/pronto`, `python -m app.verificar_restauracao`, checklist. Backup do MySQL: responsável pelo banco | `core/monitoramento.py`, `verificar_restauracao.py`, `docs/OPERACAO_MONITORAMENTO.md` | banco fora → 503 e volta sem reiniciar, conexões encerradas com `KILL` e recuperação, validação pós-restauração íntegra e adulterada | **Parcial** | `test_operacao.py` (7/7), `test_conexao.py` | Backup/restauração do MySQL não verificados aqui (responsável pelo banco) |
| RNF05 | Monitoramento de desempenho das consultas | Aplicação: tempo por requisição, p95 por rota, latência do banco, pool, falhas de conexão (`/api/monitoramento`), logs JSON. Consultas SQL: responsável pelo banco | `core/logs.py`, `core/monitoramento.py`, `routes/saude.py` | logs JSON, métricas por rota, health pronto, falha/recuperação no log | **Parcial** | `test_operacao.py` | Métricas por consulta SQL (slow log/Performance Schema) com o responsável pelo banco; métricas em memória |

## Pendências

1. **Banco oficial não conectado.** Todos os testes rodaram na cópia local fictícia com o mesmo schema. Ao conectar:
   `/api/health/banco`, `python -m app.verificar_restauracao` e as consultas de `docs/CONFERENCIA_RELATORIOS.md`.
2. **RNF03 (OCI) não atendido** por decisão do projeto; ajustar o texto do requisito na entrega acadêmica.
3. **RNF04 e RNF05 parciais:** dependem do backup e das métricas de SQL do responsável pelo banco.
4. **HTTPS** inexistente (sem hospedagem); token em `localStorage`.
5. **Dependências:** 2 alertas do dnspython (sem versão corrigida) e 2 do React Router 6 (risco baixo, decisão do Diego).
6. **Diferença de perfis:** RF01 fala em quatro; o sistema tem cinco (Certificadora).
7. Limitações funcionais: evidências por link, só transações na cadeia de HASH, `quantidade_bloqueada` usada também para
   "aguardando validação", métricas e limite de login em memória.

## Prontidão para apresentação acadêmica

- **Pronto para demonstrar localmente** (Docker Compose, dados `[FICTÍCIO]`): todos os RF01–RF09 e RNF01–RNF02 têm
  implementação e testes executados com sucesso.
- **Não pronto como sistema em produção:** sem banco oficial conectado, sem hospedagem e sem HTTPS.
- Recomendações antes da apresentação: conectar e validar o banco oficial (ou apresentar explicitamente com a cópia
  local), alinhar RNF03 com o professor, e trazer do colega a evidência do backup e das métricas de SQL.
