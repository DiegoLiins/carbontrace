# Operação: indisponibilidade do banco, recuperação e monitoramento da API

O backup e a restauração do MySQL são do responsável pelo banco. Este documento descreve o que a API faz quando o banco
falha, como ela se recupera, como validar a aplicação depois de uma restauração e como usar os dados de monitoramento.

## 1. Comportamento durante a indisponibilidade do banco

| Situação | Resposta da API | Código | Log |
|---|---|---|---|
| Banco fora do ar, conexão recusada ou perdida (MySQL 2002, 2003, 2006, 2013…) | 503 | `BANCO_INDISPONIVEL` | `ERROR carbontrace.monitoramento` uma vez na queda (`evento=BANCO_INDISPONIVEL`) |
| Senha do banco errada (1045) | 503 | `BANCO_INDISPONIVEL` | idem |
| Pool de conexões esgotado | 503 | `BANCO_OCUPADO` | `ERROR` |
| Usuário da aplicação sem privilégio (1044, 1142, 1143) | 500 | `PERMISSAO_BANCO` | `ERROR` |
| Trigger de imutabilidade (1644) | 409 | `REGISTRO_IMUTAVEL` | — |
| CHECK do banco violado (3819) | 409 | `RESTRICAO_VIOLADA` | — |
| Outro erro de banco | 500 | `ERRO_BANCO` | `ERROR` com o detalhe |
| Erro inesperado no código | 500 | `ERRO_INTERNO` + `id_requisicao` | `ERROR` com o detalhe completo e o mesmo id |

- A resposta nunca mostra detalhes técnicos; o `id_requisicao` (também no cabeçalho `X-Request-ID`) liga a mensagem ao log.
- Operações de escrita são transacionais: uma falha no meio desfaz tudo (rollback), sem gravação parcial.
- O frontend mostra a mensagem `detail` recebida.

## 2. Reconexão

- `pool_pre_ping=True`: antes de usar uma conexão do pool a API testa se ela está viva e, se não estiver, abre outra.
- `pool_recycle` (padrão 1800 s) renova conexões antigas; `DB_CONNECT_TIMEOUT` (padrão 10 s) limita a espera por conexão.
- Quando o banco volta, a primeira conexão nova registra no log `Conexão com o banco de dados restabelecida`
  (`evento=BANCO_RECUPERADO`). Não é preciso reiniciar a API.
- Limitação conhecida: se o banco estiver fora no primeiro start, o administrador inicial só é criado no próximo start.

## 3. Health checks

| Rota | Acesso | Uso |
|---|---|---|
| `GET /health`, `GET /api/health` | público | **viva**: sempre 200; informa `banco: ok/indisponivel` e a latência. Usado pelo `HEALTHCHECK` do Docker |
| `GET /api/health/pronto` | público | **pronta para atender**: 200 com o banco ok, 503 sem banco. Usar em balanceadores e após uma restauração |
| `GET /api/health/banco` | Administrador | diagnóstico: tabelas, triggers, privilégios, versão do MySQL e pool |
| `GET /api/monitoramento` | Administrador | métricas da seção 6 |

## 4. Validação da aplicação após restauração

1. O responsável pelo banco confirma a restauração e informa o horário do backup usado.
2. `GET /api/health/pronto` deve responder 200.
3. Rodar `python -m app.verificar_restauracao` (somente leitura). Saída 0 = validada, 1 = problemas, 2 = erro. Confere:
   - conexão;
   - estrutura: tabelas esperadas, triggers de imutabilidade e privilégios mínimos do usuário da aplicação;
   - cadeia de HASH do `historico_ledger` (mesma auditoria do Prompt 11);
   - consistência: carteiras não passam do total emitido, anúncios ativos não passam do saldo, toda transação tem item,
     toda transação concluída tem aprovação do Auditor.
4. Como Administrador, conferir `GET /api/health/banco` (deve vir `status: ok`) e executar a auditoria de HASH na tela Integridade.
5. Comparar os indicadores do dashboard com as consultas de `docs/CONFERENCIA_RELATORIOS.md`.
6. Transações feitas depois do horário do backup não existem mais no banco restaurado; avisar os usuários afetados.

## 5. Testes de integração após recuperação

- Automatizados (`backend/tests/test_operacao.py` e `test_conexao.py`): banco fora → 503 e volta sem reiniciar;
  todas as conexões da aplicação encerradas no MySQL (`KILL`) → as requisições seguintes funcionam; health `pronto`
  503/200; queda e volta registradas uma vez no log; validação pós-restauração com banco íntegro e com saldo adulterado.
- Contra o banco restaurado (sem dados de teste): itens 2 a 5 da seção 4, mais um login e a abertura do dashboard,
  do marketplace e da tela Integridade com um usuário de cada perfil.
- A suíte completa (`pytest`) cria um banco isolado `carbontrace_test`; não deve ser executada no banco oficial.

## 6. Monitoramento

- **Logs estruturados:** `LOG_FORMAT=json` (padrão em produção) gera uma linha JSON por evento com `data_hora` (UTC),
  `nivel`, `logger`, `mensagem`, `id_requisicao`, `metodo`, `rota` (modelo, ex. `/api/projetos/{id_projeto}`), `caminho`,
  `status`, `duracao_ms`, `evento` e, em erros, `erro` com o detalhe. `LOG_FORMAT=texto` para desenvolvimento.
  Nunca são registrados cabeçalhos, tokens, corpo ou query string.
- **Registro de erros:** 4xx em `WARNING`, 5xx em `ERROR`; exceções com o detalhe completo.
- **Tempo de resposta:** em todo log de requisição (`duracao_ms`) e no cabeçalho `X-Response-Time`.
- **Monitoramento das rotas** (`GET /api/monitoramento`, em memória, zera ao reiniciar): por método e rota, chamadas,
  erros 4xx e 5xx, mediana, p95, máximo e média (últimas 500 amostras por rota), ordenado pelo p95; total de requisições;
  estado do banco, nº de falhas de conexão, última falha, último erro, última recuperação, latência e uso do pool.

## 7. Como usar os dados para achar gargalos

1. **Rotas lentas:** em `/api/monitoramento`, olhar as primeiras rotas (maior p95). p95 muito acima da mediana indica
   lentidão em parte das chamadas (dados maiores, concorrência ou espera por trava).
2. **Banco ou aplicação?** Comparar a `latencia_ms` do banco com o p95 da rota. Latência baixa e p95 alto apontam para
   consultas da rota (enviar ao responsável pelo banco) ou processamento na API.
3. **Pool:** `em_uso` perto de `tamanho + overflow` e respostas 503 `BANCO_OCUPADO` indicam conexões insuficientes ou
   transações longas.
4. **Falhas:** `falhas_conexao` subindo e eventos `BANCO_INDISPONIVEL`/`BANCO_RECUPERADO` no log mostram quedas e a duração.
5. **Cruzar com as métricas de SQL** do responsável pelo banco (slow query log, Performance Schema): usar o horário
   (`data_hora` em UTC) e a `rota` das requisições lentas para localizar as consultas correspondentes. O `id_requisicao`
   identifica a requisição em todas as linhas de log.
6. **Erros:** `erros_5xx` por rota e as linhas `ERROR` com o mesmo `id_requisicao` mostram onde e por que falhou.
7. Rotas já conhecidas por fazer mais leituras: relatórios e dashboard (agregações), auditoria de HASH (lê a cadeia
   inteira) e listagem de créditos com situação derivada.
