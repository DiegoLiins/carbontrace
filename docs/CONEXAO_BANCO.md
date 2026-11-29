# Conexão da API (FastAPI) com o MySQL

Como o backend se conecta ao banco do CarbonTrace. O schema usado é **exclusivamente** o entregue pelo responsável pelo banco (`database/oficial/01_schema_consolidado.sql`) mais os ajustes autorizados (`02_ajustes_aplicacao.sql`). A aplicação **não cria** tabelas, colunas nem migrations: os modelos SQLAlchemy apenas mapeiam as tabelas existentes.

## Caminho de uma requisição

```
Navegador (React) ──HTTP /api──▶ FastAPI ──rota──▶ serviço ──▶ repositório/ORM ──Session──▶ pool ──PyMySQL──▶ MySQL
```

- O frontend nunca fala com o MySQL.
- `app/core/database.py`: `engine` (pool) e `SessionLocal`. `get_db()` abre uma sessão por requisição, faz `rollback` se der erro e sempre a devolve ao pool.
- Serviços (`app/services/`) controlam as transações (`commit` e `FOR UPDATE` nas operações de saldo). Repositórios (`app/repositories/`) concentram as consultas reutilizadas.

## Variáveis de ambiente

Ficam em `.env` (nunca versionado, veja `.env.example`) ou no ambiente do servidor. Não há credenciais no código.

| Variável | Padrão | Uso |
|---|---|---|
| `DATABASE_HOST` / `DATABASE_PORT` | `localhost` / `3306` | Servidor MySQL |
| `DATABASE_NAME` | `carbontrace` | Banco |
| `DATABASE_USER` / `DATABASE_PASSWORD` | `carbontrace` / `carbontrace` (só development) | Usuário da aplicação. `root` é recusado ao iniciar; fora de development a senha padrão também |
| `DB_POOL_SIZE` | `5` | Conexões mantidas abertas |
| `DB_MAX_OVERFLOW` | `10` | Conexões extras em pico |
| `DB_POOL_TIMEOUT` | `30` s | Espera por conexão livre; esgotado → 503 `BANCO_OCUPADO` |
| `DB_POOL_RECYCLE` | `1800` s | Renova conexões antes do `wait_timeout` do MySQL |
| `DB_CONNECT_TIMEOUT` | `10` s | Tempo máximo para abrir conexão |
| `LOG_LEVEL` | `INFO` | Nível dos logs `carbontrace` |

`pool_pre_ping` testa a conexão antes de usá-la: se o MySQL reiniciar, a API reconecta sozinha.

## Usuário com privilégios mínimos

A API nunca usa `root`. O usuário da aplicação precisa apenas de:

```sql
-- Executar como administrador do MySQL (responsável pelo banco). Troque a senha.
CREATE USER 'carbontrace_app'@'%' IDENTIFIED BY '<senha forte>';
GRANT SELECT, INSERT, UPDATE ON carbontrace.* TO 'carbontrace_app'@'%';
-- Única exclusão feita pela aplicação: desvincular metodologia ao editar um projeto.
GRANT DELETE ON carbontrace.projeto_metodologia TO 'carbontrace_app'@'%';
```

Sem `DELETE` geral, `DROP`, `ALTER`, `CREATE`, `TRIGGER` ou `GRANT OPTION`. Mesmo assim, os triggers continuam barrando alterações no histórico (proteção dupla).

- **Local:** `database/local/03_usuario_aplicacao.sh` cria esse usuário quando o volume do MySQL é criado. Volume antigo (com o usuário de privilégio total da versão anterior): `docker compose down -v && docker compose up -d --build` e depois `docker compose exec backend python -m app.seed` (apaga os dados locais).
- **Testes:** `ct_app_test`, com os mesmos privilégios.
- **Banco oficial:** o responsável pelo banco aplica o SQL acima e entrega host, porta, nome, usuário e senha, que vão só para as variáveis de ambiente.

## Saúde e verificação da conexão

| Rota | Acesso | Retorno |
|---|---|---|
| `GET /api/health` (e `/health`) | público | `{"status": "ok"\|"degradado", "banco": "ok"\|"indisponivel", "latencia_ms"}`. É usada no healthcheck do Docker |
| `GET /api/health/banco` | Administrador | banco, usuário conectado, versão do MySQL, latência, estado do pool, tabelas esperadas ausentes, privilégios faltando e alertas de privilégio excessivo. `status: "atencao"` quando algo diverge |

Os triggers aparecem como `triggers_verificados: false` quando o usuário não tem o privilégio `TRIGGER`, porque o MySQL só lista triggers para quem tem esse privilégio. Isso é o esperado com o usuário mínimo, e a conferência fica com o responsável pelo banco (`SHOW TRIGGERS`).

## Tratamento de falhas

| Situação | Código MySQL | Resposta |
|---|---|---|
| Banco fora do ar, conexão perdida, senha recusada | 2002/2003/2006/2013/1045… | 503 `BANCO_INDISPONIVEL` |
| Pool esgotado | — | 503 `BANCO_OCUPADO` |
| Usuário da aplicação sem privilégio para a operação | 1142/1143/1044 | 500 `PERMISSAO_BANCO` (erro de configuração, registrado em log) |
| Trigger de imutabilidade (`SQLSTATE 45000`) | 1644 | 409 `REGISTRO_IMUTAVEL` |
| CHECK violado | 3819 | 409 `RESTRICAO_VIOLADA` |
| Outros erros de banco | — | 500 `ERRO_BANCO` (detalhe só no log) |

## Logs

- Logger `carbontrace`, uma linha por requisição: `id=<X-Request-ID> GET /api/creditos 200 12.3ms`. Respostas 4xx usam WARNING e 5xx usam ERROR.
- O cabeçalho `X-Request-ID` é aceito ou gerado e volta na resposta, para relacionar a tela com o log.
- Nunca são registrados cabeçalhos (token), corpo (senhas) nem a query string.
- Falhas de banco registram o código e a mensagem do MySQL; credenciais nunca aparecem.

## Testes

`backend/tests/test_conexao.py` roda contra um MySQL real:
- saúde e diagnóstico (acesso por perfil, schema, privilégios, tabela ausente);
- consultas com o usuário da aplicação;
- bloqueio de `DELETE` no histórico por falta de privilégio;
- banco fora do ar e senha errada (503);
- usuário somente leitura (500 `PERMISSAO_BANCO`);
- remoção de metodologia com o privilégio mínimo;
- logs sem dados sensíveis.

## Ligar ao banco oficial

1. O responsável pelo banco roda `01_schema_consolidado.sql` e `02_ajustes_aplicacao.sql` e cria o usuário acima.
2. Preencher `DATABASE_*` no ambiente do servidor, sem commitar.
3. Subir a API e conferir `GET /api/health` e depois `GET /api/health/banco` com o administrador: `status: "ok"`, sem tabelas faltando e sem alertas.
