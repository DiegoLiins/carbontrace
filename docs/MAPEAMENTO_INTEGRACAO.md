# Mapeamento da integração com o banco oficial

> **Situação:** proposta aguardando aprovação. Nenhuma conexão com o banco oficial foi feita e nenhuma tabela, coluna, trigger, view ou procedure foi criada ou alterada.

## 1. Fontes analisadas

Materiais entregues pelo responsável pelo banco, guardados sem edição em [`database/oficial/`](../database/oficial/):

| Arquivo | Conteúdo |
|---|---|
| `carbontrace.sql` | Script MySQL das 19 tabelas |
| `der-workbench.png` | DER do MySQL Workbench (modelo lógico) |
| `der-conceitual.png` | DER conceitual em notação pé-de-galinha |
| `CarbonTrace_Especificacao_Tecnica_para_Devin.docx` | Especificação técnica: regras de domínio, constraints, fluxos e decisões em aberto |

O `CONTRATO_BANCO_DE_DADOS.md` não foi entregue. A especificação técnica cobre a maior parte do conteúdo dele, mas não define triggers, views, procedures, padrão de HASH, privilégios nem ambiente OCI (ver seção 11).

### 1.1 Execução do script numa cópia local descartável

O script foi executado num MySQL 8.0 temporário (container `ct-oficial-teste`, porta 127.0.0.1:3307). Esse banco não é o oficial: serviu apenas para conferir o script.

| Verificação | Resultado |
|---|---|
| Tabelas criadas | 19, iguais à especificação e ao DER |
| Perfis inseridos | 4 (`ADMINISTRADOR`, `VENDEDOR`, `COMPRADOR`, `AUDITOR`) |
| CHECKs e FKs compostas | Todos presentes (`chk_endereco_proprietario`, `chk_telefone_proprietario`, `chk_registro_emissao_quantidade`, `fk_evidencia_monitoramento_projeto`, `fk_credito_monitoramento_projeto` etc.) |
| Triggers | **Nenhum** |
| Views / procedures / functions | **Nenhuma** |
| Índices além de PK, UNIQUE e FK | Nenhum |
| Charset / collation | `utf8mb4` / `utf8mb4_0900_ai_ci` (padrão do servidor; o script não define) |
| Erros | 1: `ERROR 3821 at line 592: Check constraint 'registro_emissao_chk_1' is not found` |

Observações sobre o script (para o responsável pelo banco):

1. O script é um registro da sessão de criação, e não um script limpo: começa com `use carbontrace;` sem `CREATE DATABASE`, cria `perfis`/`empresas` e depois renomeia, e mistura `SHOW CREATE TABLE`, `DESCRIBE` e `SELECT`.
2. A linha 592 repete `ALTER TABLE registro_emissao DROP CHECK registro_emissao_chk_1`, que já tinha sido removido. Em execução sem `--force`, o script **para nesse ponto** e não cria a FK composta de `evidencia` nem a de `credito`.
3. Os `DROP FOREIGN KEY evidencia_ibfk_2` e `credito_ibfk_2` dependem de nomes gerados automaticamente pelo MySQL. Funcionaram aqui, mas é mais seguro nomear as FKs.
4. Sugestão: um script consolidado e idempotente (um `CREATE TABLE` final por tabela, constraints nomeadas, `CREATE DATABASE ... CHARACTER SET utf8mb4`), para a aplicação e os testes conseguirem recriar o banco do zero.

## 2. Visão geral: o banco oficial é diferente do protótipo

O protótipo usa o schema provisório (`database/init.sql`, 7 tabelas). O banco oficial tem outro modelo de domínio:

| Conceito | Protótipo (provisório) | Banco oficial |
|---|---|---|
| Dono de projeto e créditos | Usuário (`proprietario_id`) | **Empresa** (`id_empresa`), com usuário responsável |
| Crédito | Lote indivisível com um único dono | Lote emitido (`credito`) cujo saldo é distribuído em **carteiras** por empresa (`carteira_credito`), com transferência **parcial** |
| Validação | Auditor valida o **crédito** (`validacoes`) | Certificadora avalia **projeto** e **monitoramento**; auditor emite parecer sobre **transação** (`auditoria_transacao`) |
| Geração de créditos | Vendedor registra crédito; auditor valida | Crédito é emitido após projeto aprovado (`APROVACAO_PROJETO`) ou monitoramento aprovado (`MONITORAMENTO`) |
| Transação | 1 crédito inteiro, comprador e vendedor (usuários), com preço | Empresa origem → destino, vários itens com quantidade, status `PENDENTE/CONCLUIDA/CANCELADA`, **sem preço** |
| Venda dupla | `UNIQUE(credito_id)` em `transacoes` | Saldo em carteira com `CHECK >= 0` + bloqueio no backend |
| HASH | Cadeia única para crédito, validação e transação | `historico_ledger`, ligado **apenas a transação** |
| Imutabilidade | Triggers no banco | **Sem triggers**; responsabilidade do backend e dos privilégios |
| Perfil | ENUM `ADMIN` | Tabela `perfil`, nome `ADMINISTRADOR` |

Consequência: a integração não é uma troca de nomes de tabela. Os modelos, repositórios, serviços, schemas da API e várias telas precisam ser adaptados. As novas entidades (empresa, certificadora, metodologia, monitoramento, evidência, carteira) também exigem telas que hoje não existem.

## 3. Funcionalidades × tabelas × colunas

### RF01 — Usuários e perfis

| Operação | Tabelas | Colunas |
|---|---|---|
| Login | `usuario`, `perfil` | `usuario.email`, `senha_hash`, `ativo`, `id_perfil` → `perfil.nome` |
| Autocadastro / cadastro pelo admin | `usuario` (+ opcional `empresa`, `endereco`, `telefone`) | `id_perfil`, `id_empresa` (opcional), `nome`, `cpf` (obrigatório, único), `email` (único), `senha_hash`, `ativo`, `criado_em` |
| Listar / ativar / desativar | `usuario`, `perfil` | `ativo` |
| Log de login e ações | `log_auditoria` | `id_usuario` (NULL para login inválido), `acao`, `entidade`, `id_registro_afetado`, `detalhes`, `data_hora`, `endereco_ip` |

Ajustes na aplicação: CPF passa a ser obrigatório no cadastro; o perfil vira FK para `perfil` e o nome `ADMIN` passa a `ADMINISTRADOR`; o vínculo com empresa entra no token/sessão para checar autorização por empresa.

### Cadastros de apoio (novos na aplicação)

| Funcionalidade | Tabelas | Regras do banco |
|---|---|---|
| Empresas | `empresa` | `cnpj` único; `status` em `PENDENTE/ATIVA/INATIVA`; `email` **não** é único |
| Certificadoras | `certificadora` | `cnpj` e `licenca` únicos; `status` `ATIVA/INATIVA` |
| Endereços | `endereco` | exatamente um titular (empresa, usuário ou certificadora); no máximo um por usuário |
| Telefones | `telefone` | idem; `tipo` `CELULAR/FIXO` |
| Metodologias | `metodologia`, `projeto_metodologia` | `UNIQUE(nome, versao)`; N:N com projeto |

### RF02 — Projetos ambientais

| Operação | Tabelas | Colunas |
|---|---|---|
| Cadastrar / editar | `projeto`, `projeto_metodologia` | `id_empresa` (obrig.), `id_usuario_responsavel` (obrig.), `id_certificadora` (opcional), `nome`, `descricao`, `tipo` (VARCHAR livre), `localizacao`, `area_hectares`, `data_inicio`, `data_termino_prevista`, `data_termino_real`, `status`, `criado_em` |
| Status | `projeto.status` | `EM_ANALISE`, `AGUARDANDO_CERTIFICACAO`, `APROVADO`, `REJEITADO`, `SUSPENSO` |
| Evidências | `evidencia` | `id_projeto`, `id_monitoramento` (opcional, mesmo projeto via FK composta), `titulo`, `tipo`, `caminho_arquivo`, `data_envio` |

Ajustes: o campo `metodologia` (texto) do protótipo vira associação com `metodologia`; o status `ATIVO/INATIVO` vira o ciclo acima; o projeto passa a pertencer a uma empresa. A tabela não tem `atualizado_em`.

### RF03 — Geração (emissão) de créditos

| Operação | Tabelas | Colunas |
|---|---|---|
| Registrar monitoramento | `monitoramento` | `id_projeto`, `periodo_inicio`, `periodo_fim` (≥ início), `descricao`, `status` (`EM_ANDAMENTO/CONCLUIDO/APROVADO/REPROVADO`), `detalhamento_status`, `registrado_em` |
| Registrar resultado | `registro_emissao` | `id_monitoramento`, `tipo` (`EMISSAO/REDUCAO/REMOCAO`), `quantidade_tco2e` (> 0), `data_registro`, `descricao` |
| Emitir crédito | `credito` + `carteira_credito` | `credito.id_projeto`, `id_monitoramento`, `codigo_rastreabilidade` (único), `quantidade_tco2e` (> 0), `origem_emissao`, `data_emissao`, `status`; carteira inicial da empresa do projeto com `quantidade_disponivel = quantidade_tco2e` |

Regras: `origem_emissao = MONITORAMENTO` exige monitoramento do mesmo projeto com status `APROVADO` (o status é checado no backend; o pertencimento, pela FK composta). `APROVACAO_PROJETO` exige `id_monitoramento NULL` e projeto `APROVADO` (checado no backend).

### RF04 / RF06 — Transações e prevenção de venda dupla

| Operação | Tabelas | Colunas |
|---|---|---|
| Criar transação | `transacao`, `item_transacao` | `id_empresa_origem`, `id_empresa_destino` (diferentes), `id_usuario`, `tipo` (`COMPRA_VENDA/TRANSFERENCIA`), `status`, `data_transacao`, `descricao`; itens com `id_credito`, `quantidade` (> 0), `UNIQUE(id_transacao, id_credito)` |
| Reservar / concluir / cancelar | `carteira_credito`, `transacao`, `historico_ledger` | `quantidade_disponivel`, `quantidade_bloqueada` (ambas ≥ 0), `atualizado_em` |
| Histórico | `transacao`, `item_transacao`, `credito`, `empresa` | — |

### RF05 — Validação por auditor

No banco oficial, o perfil `AUDITOR` audita **transações** (`auditoria_transacao`: `id_transacao`, `id_usuario`, `resultado` `PENDENTE/APROVADA/REPROVADA`, `parecer`, `data_auditoria`; várias auditorias por transação). A aprovação de projetos e monitoramentos é da **certificadora**, que não é usuário do sistema. Ver pendência P3.

### RF07 — Auditoria por HASH

`historico_ledger`: `id_transacao`, `hash_anterior` (NULL no primeiro), `hash_atual` (CHAR(64), único), `dados_registro` (JSON), `registrado_em`. Ver seção 8.

### RF08 / RF09 — Relatórios e dashboard

| Indicador | Fonte no banco oficial |
|---|---|
| Projetos por status | `projeto.status` (passa a existir "aguardando validação" e "aprovado" de fato) |
| tCO₂e reduzidas/removidas | `registro_emissao` (`tipo`, `quantidade_tco2e`) em monitoramentos `APROVADO` |
| tCO₂e emitidas em créditos | `SUM(credito.quantidade_tco2e)` |
| Saldo disponível / bloqueado | `carteira_credito` |
| tCO₂e comercializadas | `SUM(item_transacao.quantidade)` em transações `CONCLUIDA` do tipo `COMPRA_VENDA` |
| Quantidade de transações | `transacao` por status/tipo |
| Volume financeiro (R$) | **Não disponível** (não há preço no banco) |

Não há views de agregação: as consultas ficam em `repositories/` até o responsável decidir criar views.

## 4. Relacionamentos usados pela aplicação

- `perfil 1:N usuario`; `empresa 1:N usuario` (opcional no usuário).
- `empresa 1:N projeto`; `usuario 1:N projeto` (responsável); `certificadora 1:N projeto` (opcional).
- `projeto N:N metodologia` via `projeto_metodologia`.
- `projeto 1:N monitoramento 1:N registro_emissao`.
- `projeto 1:N evidencia`; `monitoramento 1:N evidencia` (opcional, mesmo projeto).
- `projeto 1:N credito`; `monitoramento 1:N credito` (opcional, mesmo projeto).
- `empresa 1:N carteira_credito N:1 credito` (uma posição por empresa e crédito).
- `empresa 1:N transacao` (origem e destino); `usuario 1:N transacao`.
- `transacao 1:N item_transacao N:1 credito`.
- `transacao 1:N auditoria_transacao`; `transacao 1:N historico_ledger`.
- `usuario 1:N log_auditoria` (opcional).
- Endereço e telefone: exatamente um titular entre empresa, usuário e certificadora.

## 5. Views e procedures disponíveis

Nenhuma. O script não define views, procedures, functions nem triggers. Toda a lógica transacional fica no backend (`services/`), como a especificação prevê. Se o responsável pelo banco quiser criar procedures (por exemplo, para concluir transações), a aplicação passa a chamá-las.

## 6. Operações que exigem transação SQL

| Operação | Passos dentro de uma única transação InnoDB |
|---|---|
| Emitir crédito | validar projeto/monitoramento aprovado; inserir `credito`; inserir `carteira_credito` da empresa emissora; `log_auditoria` |
| Criar transação (com reserva) | `SELECT ... FOR UPDATE` nas carteiras de origem (ordem fixa por `id_credito` para evitar deadlock); validar saldo; inserir `transacao` `PENDENTE` e itens; mover disponível → bloqueado |
| Concluir transação | `SELECT ... FOR UPDATE` na transação (rejeitar se não `PENDENTE`); debitar bloqueado da origem; creditar destino (inserir carteira ou somar na existente); `status = CONCLUIDA`; inserir `historico_ledger`; `log_auditoria`; COMMIT ou ROLLBACK total |
| Cancelar transação | travar transação e carteiras; bloqueado → disponível; `status = CANCELADA`; ledger (a confirmar); log |
| Aprovar monitoramento / projeto | atualizar status com transição válida; log |
| Cadastro de usuário com endereço/telefone | inserir usuário e dependentes juntos |

Requisitos da especificação: idempotência, checagem de linhas afetadas, retry limitado em deadlock e teste de duas transferências concorrentes. O banco não tem coluna de chave de idempotência; a alternativa sem alterar o schema é tornar concluir/cancelar idempotentes pelo status (`PENDENTE` → só uma vez). Ver P6.

## 7. Regras de integridade

| Regra | Garantida pelo banco | Garantida pelo backend |
|---|---|---|
| CNPJ, CPF, e-mail de usuário, código de rastreabilidade, licença únicos | ✔ UNIQUE | mensagem amigável (409) |
| E-mail de empresa repetido permitido | ✔ (sem UNIQUE) | não validar unicidade |
| Endereço/telefone com exatamente um titular | ✔ CHECK | — |
| Evidência e crédito no mesmo projeto do monitoramento | ✔ FK composta | — |
| Origem do crédito × `id_monitoramento` | ✔ CHECK | — |
| Monitoramento `APROVADO` antes de emitir crédito | ✘ | ✔ |
| Projeto `APROVADO` antes de emitir por `APROVACAO_PROJETO` | ✘ | ✔ |
| Quantidades > 0 e saldos ≥ 0 | ✔ CHECK | validação prévia |
| Soma das carteiras ≤ quantidade emitida | ✘ (cruza tabelas) | ✔ com bloqueio |
| Origem ≠ destino | ✔ CHECK | — |
| Usuário opera só pela própria empresa | ✘ | ✔ |
| Só `AUDITOR` registra `auditoria_transacao` | ✘ (FK só garante existência) | ✔ |
| Transições de status válidas | ✘ | ✔ |
| Imutabilidade de transações concluídas, ledger e logs (RNF01) | ✘ sem triggers | ✔ parcialmente; ver P2 |
| Path traversal em `evidencia.caminho_arquivo` | ✘ | ✔ |

## 8. Prevenção de venda duplicada

Com transferência parcial, "venda dupla" passa a significar **vender mais saldo do que existe**. Mecanismos:

1. `CHECK (quantidade_disponivel >= 0)` e `CHECK (quantidade_bloqueada >= 0)`: o banco recusa saldo negativo.
2. `SELECT ... FOR UPDATE` nas linhas de `carteira_credito` da origem antes de reservar, com ordem fixa de bloqueio.
3. Reserva (disponível → bloqueado) antes da conclusão, para que duas transações pendentes não usem o mesmo saldo.
4. Conclusão e cancelamento só a partir de `PENDENTE`, com a linha da transação travada, para não mover o saldo duas vezes.
5. `UNIQUE(id_transacao, id_credito)` evita item duplicado na mesma transação.
6. Teste automatizado com duas compras concorrentes do mesmo saldo.

O `UNIQUE(credito_id)` do protótipo deixa de existir, porque um crédito pode aparecer em várias transações.

## 9. Campos da auditoria por HASH

O banco define a estrutura (`historico_ledger`), mas não o padrão. Proposta para o responsável validar (P1):

- **Escopo:** um registro por evento de transação (criação, conclusão, cancelamento).
- **Cadeia:** global (o `hash_anterior` é o `hash_atual` do último registro de toda a tabela) ou por transação — a decidir.
- **`dados_registro` (JSON):** `id_transacao`, `tipo`, `status`, `evento`, `id_empresa_origem`, `id_empresa_destino`, `id_usuario`, `data_transacao`, itens ordenados por `id_credito` com `codigo_rastreabilidade` e `quantidade` (string decimal com 4 casas).
- **`hash_atual`:** SHA-256 em hexadecimal minúsculo (64 caracteres, compatível com `CHAR(64)`) de `hash_anterior` (ou vazio) + JSON canônico (chaves ordenadas, sem espaços, UTF-8).
- **Verificação:** recalcular a cadeia em ordem de `id_historico` e comparar.

Lacuna: créditos emitidos, monitoramentos e aprovações não entram no ledger, porque `historico_ledger.id_transacao` é obrigatório. Hoje o protótipo também encadeia créditos e validações.

## 10. Incompatibilidades e dependências

| # | Incompatibilidade | Impacto | Proposta |
|---|---|---|---|
| I1 | Não há **preço** em `transacao` nem `item_transacao` | Marketplace, valor total, volume em R$ e relatórios financeiros não têm onde ser gravados | Decidir: incluir preço no banco (decisão do responsável) ou retirar valores monetários da aplicação |
| I2 | Não há **oferta/anúncio** (crédito "à venda", preço pedido) | O marketplace não consegue listar ofertas | Decidir: tabela de oferta (responsável pelo banco), ou tratar todo saldo disponível como ofertável sem preço |
| I3 | Validação de **crédito** pelo auditor não existe; auditor avalia **transação** | Telas de auditoria, ciclo de vida do crédito e RF05 precisam ser redefinidos | Mapear RF05 para `auditoria_transacao`; definir se a conclusão da transação exige auditoria aprovada |
| I4 | **Certificadora** aprova projeto/monitoramento, mas não é usuário | Não há perfil para registrar a aprovação no sistema | Definir quem registra (ADMINISTRADOR em nome da certificadora?) |
| I5 | **Sem triggers** de imutabilidade (RNF01) | Transações concluídas, ledger e logs podem ser alterados por qualquer conta com UPDATE/DELETE | Triggers pelo responsável, ou usuário da aplicação sem UPDATE/DELETE nessas tabelas |
| I6 | Ledger só cobre transações | RF07 não cobre emissão de crédito | Aceitar o escopo ou o responsável ampliar |
| I7 | `status` de `credito` (`VENDIDO`, `RESERVADO`) não combina com transferências parciais (ponto em aberto da própria especificação) | Exibição de status | Usar `carteira_credito` como fonte da posição; status do crédito só para `DISPONIVEL/CANCELADO` até a decisão |
| I8 | Perfil `ADMINISTRADOR` × `ADMIN` | Autorização e frontend | Adaptar a aplicação (sem impacto no banco) |
| I9 | Compradores e vendedores operam **por empresa**; `usuario.id_empresa` é opcional | Usuário sem empresa não pode comprar/vender | Exigir empresa no cadastro de VENDEDOR/COMPRADOR (regra no backend) |
| I10 | `projeto.tipo` é texto livre; protótipo usa lista fixa | Filtros e gráficos por tipo | Lista de valores sugeridos no frontend, ou catálogo definido pelo responsável |
| I11 | Sem campo de **idempotência** | Requisito da seção 8 da especificação | Idempotência por status (sem alterar o schema) ou coluna nova (decisão do responsável) |
| I12 | Sem tabela para **auditorias de HASH** executadas (`auditorias_hash` no protótipo) | Histórico de verificações | Registrar em `log_auditoria` (`acao = VERIFICACAO_LEDGER`, resultado em `detalhes`) |
| I13 | Limite de tentativas de login está em memória | Não sobrevive a restart nem a múltiplas instâncias | Contar falhas em `log_auditoria` |
| I14 | Script não roda do zero sem `--force` (seção 1.1) | Testes automatizados e CI | Script consolidado pelo responsável |
| I15 | Sem `CHARACTER SET`, timezone e índices definidos | Acentuação, datas e desempenho | Confirmar `utf8mb4`, UTC e índices para relatórios |

## 11. Pendências para alinhamento com o responsável pelo banco

| # | Pergunta |
|---|---|
| P1 | Padrão do HASH: algoritmo, campos, serialização, cadeia global ou por transação, eventos que geram registro |
| P2 | Imutabilidade: haverá triggers? Quais tabelas e quais operações? Qual `SQLSTATE`/mensagem? |
| P3 | Quem registra a aprovação de projetos e monitoramentos da certificadora? |
| P4 | Preço e ofertas (I1, I2): o banco terá onde gravar? |
| P5 | Momento da reserva de saldo e se a conclusão exige `auditoria_transacao` aprovada (decisões em aberto da especificação) |
| P6 | Idempotência: aceita controle por status, ou haverá coluna? |
| P7 | Semântica final de `credito.status` |
| P8 | Usuário MySQL da aplicação e privilégios (sem `root`; sem UPDATE/DELETE em ledger e logs?) |
| P9 | Script consolidado que roda do zero; charset, collation, timezone, índices |
| P10 | Ambiente OCI (MySQL HeatWave ou VM), backup e monitoramento de consultas (RNF03–RNF05) |
| P11 | Dados iniciais além dos perfis (empresas, metodologias, certificadoras de exemplo) |

## 12. Plano de integração proposto (após aprovação)

1. Responder às pendências P1–P11 (ao menos P1–P5 para começar).
2. Trocar `database/init.sql` pelo script oficial no Docker Compose e nos testes (ambiente local, com dados `[FICTÍCIO]`).
3. Reescrever `backend/app/models/` para as 19 tabelas, sem alterar o banco.
4. Adaptar repositórios e serviços por domínio: autenticação/usuários → empresas e cadastros → projetos, metodologias, monitoramentos e evidências → emissão e carteiras → transações e ledger → auditoria → relatórios.
5. Adaptar schemas da API, serviços e telas do frontend; criar as telas novas (empresas, certificadoras, metodologias, monitoramentos, carteira).
6. Implementar os 16 testes de aceitação da seção 11 da especificação, incluindo concorrência.
7. Conectar ao banco oficial por variáveis de ambiente, com usuário próprio (credenciais via mecanismo seguro).
8. Remover o schema provisório depois que a suíte passar no banco oficial.
