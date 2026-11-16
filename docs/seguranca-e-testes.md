# Segurança e testes

## Controles de segurança implementados (RNF02)

| Controle | Onde |
|---|---|
| Senhas com bcrypt (salt por usuário) e política de força | `auth/security.py`, `schemas.py` |
| JWT HS256 com expiração; `sub`, `sid` e `exp` obrigatórios; algoritmo fixo (rejeita `none`) | `auth/security.py` |
| Logout no servidor: `LOGOUT` em `log_auditoria` revoga os tokens anteriores | `services/autenticacao.py`, `auth/deps.py` |
| Perfil sempre lido do banco (claim do token não concede privilégios) | `auth/deps.py` |
| Usuário desativado perde acesso imediatamente | `auth/deps.py` |
| RBAC por endpoint + verificação de propriedade (anti-IDOR) | `deps.exigir_perfis`, routers |
| Autocadastro restrito a Vendedor/Comprador | `routers/auth.py` |
| Limite de tentativas de login e resposta genérica (sem enumeração de e-mails) | `routers/auth.py` |
| Consultas parametrizadas via ORM (SQL injection) | SQLAlchemy |
| Validação estrita de entrada (tipos, faixas, tamanhos) | Pydantic |
| CORS restrito às origens configuradas | `main.py` |
| Cabeçalhos `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control` | `main.py`, `nginx.conf` |
| Proteção contra injeção de fórmulas no CSV | `routers/relatorios.py` |
| Erros de banco não vazam detalhes internos | `main.py` |
| Container da API roda como usuário não-root | `backend/Dockerfile` |

## Testes automatizados (`backend/tests`)

| Arquivo | Cobertura |
|---|---|
| `test_auth_seguranca.py` | autocadastro, duplicidades, política de senha, limite de tentativas, admin inicial, RBAC, IDOR, usuário desativado, cabeçalhos, CSV |
| `test_perfis.py` | matriz perfil × rota (permitido/negado/sem token), logout, token adulterado/sem `sid`/`alg=none`, perfil no token ignorado, tentativas de escalonamento |
| `test_fluxo.py` | fluxo completo projeto → certificação → crédito → anúncio → compra → auditoria, regras de status |
| `test_concorrencia.py` | compras e anúncios simultâneos sem vender além do saldo |
| `test_imutabilidade_hash.py` | RNF01: triggers bloqueiam UPDATE/DELETE; RF07: cadeia SHA-256, verificação individual, detecção de adulteração |
| `test_conexao.py` | healthchecks, diagnóstico, privilégios mínimos, banco desligado, senha errada, logs sem dados sensíveis |
| `test_projetos.py`, `test_validacao.py`, `test_creditos.py` | projetos e visibilidade, validação pelo Auditor, situação e disponibilidade dos créditos |
| `test_marketplace.py` | compra válida/inválida, duplicidade, concorrência, rollback e CHECKs do banco |
| `test_auditoria_hash.py` | auditoria de HASH: sequência, relatório, adulterações controladas, rotina por linha de comando |
| `test_relatorios.py` | dashboard e relatórios conferidos com SQL direto |
| `test_seguranca_revisao.py` | SQL Injection, CORS, tokens, exposição de credenciais, documentação desligada em produção, cabeçalhos |

Resultados da revisão completa (Prompt 13): `docs/RELATORIO_TESTES.md`.

Execução: ver README. Os testes usam um banco isolado (`carbontrace_test`) recriado a cada execução.

Matriz de permissões por perfil: [`AUTENTICACAO_PERMISSOES.md`](AUTENTICACAO_PERMISSOES.md).
