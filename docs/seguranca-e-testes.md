# Segurança e testes

## Controles de segurança implementados (RNF02)

| Controle | Onde |
|---|---|
| Senhas com bcrypt (salt por usuário) e política de força | `auth/security.py`, `schemas.py` |
| JWT HS256 com expiração; `sub` e `exp` obrigatórios; algoritmo fixo (rejeita `none`) | `auth/security.py` |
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
| `test_auth.py` | registro, login, senha fraca, e-mail duplicado, perfis privilegiados, rate limit, admin inicial |
| `test_seguranca.py` | rotas sem token, token adulterado/expirado/`alg=none`, escalonamento via claim, usuário desativado, RBAC, IDOR, SQL injection, validação, CORS, cabeçalhos, CSV |
| `test_fluxo.py` | fluxo completo projeto → crédito → validação → oferta → compra → relatório/dashboard, regras de status |
| `test_venda_duplicada.py` | RF06: segunda compra, revenda, **6 compras concorrentes** (apenas 1 sucede), duplicidade direta no banco |
| `test_imutabilidade_hash.py` | RNF01: triggers bloqueiam UPDATE/DELETE; RF07: auditoria íntegra, verificação individual, detecção de adulteração com trigger removido, quebra da cadeia, erro de trigger → HTTP 409 |

Execução: ver README. Os testes usam um banco isolado (`carbontrace_test`) recriado a cada execução.
