# CarbonTrace

> Documentação técnica completa: [docs/DOCUMENTACAO_TECNICA.md](docs/DOCUMENTACAO_TECNICA.md).

> Antes de contribuir, leia o [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) (requisitos, arquitetura e regras permanentes do projeto).

Plataforma acadêmica de rastreabilidade e comercialização de créditos de carbono: cadastro de usuários e perfis, projetos ambientais, geração e validação de créditos, compra e venda, auditoria de integridade por HASH, relatórios de CO₂ evitado e dashboard.

```
React (Vite + TS + Tailwind + Recharts)  →  FastAPI (SQLAlchemy + PyMySQL)  →  MySQL 8  →  Oracle Cloud (OCI)
```

O frontend **nunca** acessa o MySQL: toda operação passa pela API (`/api`).

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `frontend/` | SPA React + TypeScript (`src/assets`, `components`, `pages`, `layouts`, `hooks`, `services`, `types`, `utils`), Nginx para produção |
| `backend/` | API FastAPI (`app/config`, `core`, `routes`, `schemas`, `services`, `repositories`, `models`, `main.py`), testes em `tests/`, `requirements.txt` |
| `database/` | Artefatos do banco: script oficial intacto, versão consolidada e ajustes autorizados em `oficial/` (ver [`database/README.md`](database/README.md)) |
| `docs/` | Documentação técnica (arquitetura, API, preparação da integração com o banco, contrato de integração, critérios de CO₂, segurança, deploy OCI) |
| `tests/` | Testes entre serviços (`smoke.sh` do ambiente Docker) |
| `docker-compose.yml` | Ambiente local (MySQL provisório + API + Web) |
| `docker-compose.oci.yml` | API/Web na OCI com banco externo (não implantado) |

## Pré-requisitos

| Ferramenta | Versão usada na validação |
|---|---|
| Git | qualquer versão recente |
| Python | 3.10+ (CI e imagem Docker usam 3.12) |
| Node.js / npm | Node 20+ / npm 10+ |
| Docker / Docker Compose | Docker 29 / Compose v2+ |
| MySQL | 8.0 (via Docker no ambiente local) |

## Dependências

- **Backend** (`backend/requirements.txt`): FastAPI, Uvicorn, Pydantic, pydantic-settings, python-dotenv, SQLAlchemy, PyMySQL, cryptography, bcrypt, PyJWT, email-validator, python-multipart, httpx. Para testes: `backend/requirements-dev.txt` (pytest).
- **Frontend** (`frontend/package.json`): React, React Router, Recharts; Vite, TypeScript, Tailwind CSS, PostCSS, ESLint.

## Configuração do ambiente

```bash
git clone https://github.com/DiegoLiins/carbontrace.git && cd carbontrace
cp .env.example .env      # preencha os valores (o .env é ignorado pelo Git)
```

| Variável | Uso |
|---|---|
| `APP_ENV` | `development` ou `production`. Fora de `development`, a API exige `SECRET_KEY` (≥ 32 caracteres), `DATABASE_PASSWORD` e `ADMIN_SENHA` próprias |
| `SECRET_KEY` | Assinatura dos tokens JWT. Em `development`, se vazia, é gerada uma chave temporária a cada start. Gere com `openssl rand -hex 32` |
| `DATABASE_HOST` / `DATABASE_PORT` / `DATABASE_NAME` / `DATABASE_USER` / `DATABASE_PASSWORD` | Conexão MySQL. O usuário `root` é recusado pela API; use o usuário de privilégios mínimos de [`docs/CONEXAO_BANCO.md`](docs/CONEXAO_BANCO.md) |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` / `DB_POOL_TIMEOUT` / `DB_POOL_RECYCLE` / `DB_CONNECT_TIMEOUT` | Pool de conexões (padrões 5 / 10 / 30 s / 1800 s / 10 s) |
| `LOG_LEVEL` | Nível dos logs da API (`INFO`) |
| `CORS_ORIGINS`, `JWT_EXPIRATION_MINUTES`, `ADMIN_EMAIL`, `ADMIN_SENHA`, `MYSQL_ROOT_PASSWORD` | Opcionais (ver comentários no `.env.example`) |
| `VITE_API_URL`, `VITE_MODO_DEMONSTRACAO` | Frontend (build): URL da API (padrão `/api`) e avisos de ambiente de demonstração (padrão desligado; `true` ativa). Com a API em outra origem, inclua essa origem no `connect-src` da CSP em `frontend/nginx.conf` |

O backend lê as variáveis do ambiente ou do arquivo `.env` (na raiz ou em `backend/`).

## Executando com Docker

```bash
docker compose up -d --build
./tests/smoke.sh                                  # confere API, banco, frontend e proxy
docker compose exec backend python -m app.seed    # (opcional) dados FICTÍCIOS de demonstração
```

> **Volume antigo:** o MySQL só executa os scripts de `database/oficial/` quando o volume `mysql_data` está vazio. Quem já rodou o protótipo com o schema provisório precisa recriar o banco local (apaga os dados locais): `docker compose down -v && docker compose up -d --build`.

- Aplicação: http://localhost:8080
- API / Swagger: http://localhost:8000/api/docs · Health: http://localhost:8000/health
- Administrador inicial em `development`: `admin@carbontrace.com` / `Admin@12345` (defina `ADMIN_SENHA` no `.env`)
- Usuários do seed (**dados fictícios**, nomes com `[FICTÍCIO]`): `vendedor@demo.com`, `vendedor2@demo.com`, `comprador@demo.com`, `auditor@demo.com`, `certificadora@demo.com`, com senha `Demo@1234`

## Executando em modo desenvolvimento

```bash
docker compose up -d mysql                        # MySQL local com o schema oficial (01 + 02)

# Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate                         # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload                     # http://localhost:8000/health

# Frontend (outro terminal)
cd frontend
npm install
npm run dev                                       # http://localhost:5173 (proxy /api → :8000)
```

## Testes e verificações

```bash
# Backend: integração e segurança contra MySQL real (cria o banco carbontrace_test a partir de database/oficial/01 e 02)
cd backend
TEST_ADMIN_DATABASE_URL=mysql+pymysql://root:root@localhost:3306/mysql .venv/bin/pytest -q

# Frontend
cd frontend
npm run lint
npm run build
```

O usuário administrativo do MySQL é usado **apenas** para criar/destruir o banco de testes; a API, inclusive nos testes, conecta com um usuário restrito. O GitHub Actions (`.github/workflows/ci.yml`) executa os testes do backend e o lint/build do frontend a cada PR.

## Situação dos requisitos

Situação no **ambiente local** com o schema oficial (`database/oficial/01` + `02`) e dados `[FICTÍCIO]`. O banco oficial real e a OCI ainda não foram conectados. Evidência = teste automatizado (`backend/tests/`).

| Requisito | Situação | Implementação | Evidência |
|---|---|---|---|
| RF01 Usuários e perfis | Implementado | 5 perfis oficiais; autocadastro Vendedor/Comprador com empresa `PENDENTE`; `/api/usuarios` (Administrador); JWT + RBAC; logout no servidor ([matriz](docs/AUTENTICACAO_PERMISSOES.md)) | `test_auth_seguranca.py`, `test_perfis.py` |
| RF02 Projetos | Implementado | `/api/projetos` por empresa, metodologias, envio à certificadora, suspensão, visibilidade por perfil, troca de responsável e histórico | `test_fluxo.py`, `test_projetos.py` |
| RF03 Emissão de créditos | Implementado | Crédito emitido na certificação do projeto ou na aprovação de monitoramento, com saldo bloqueado até a validação do Auditor | `test_fluxo.py`, `test_validacao.py`, `test_creditos.py` |
| RF04 Compra, venda e transferência | Implementado | `/api/ofertas` (preço por tCO₂e), `/api/transacoes/compras`, `/transferencias`; telas Comprar créditos, Minhas compras e comprovante com HASH | `test_fluxo.py`, `test_marketplace.py` |
| RF05 Validação/auditoria | Implementado | Certificadora decide projetos/monitoramentos; Auditor valida créditos (com justificativa, histórico imutável) e aprova/reprova transações pendentes | `test_fluxo.py`, `test_validacao.py` |
| RF06 Venda única | Implementado | Saldo movido só na conclusão, com `SELECT … FOR UPDATE` em transação, carteiras, créditos e oferta | `test_concorrencia.py`, `test_marketplace.py` |
| RF07 Auditoria de HASH | Implementado | SHA-256 encadeado em `historico_ledger`; `/api/ledger/verificar` (relatório com códigos e registros envolvidos), `/api/ledger/auditorias` e `python -m app.auditoria_hash` | `test_imutabilidade_hash.py`, `test_auditoria_hash.py` |
| RF08 Relatórios de CO₂ | Implementado; premissas em [docs/criterios-co2.md](docs/criterios-co2.md), conferência em [docs/CONFERENCIA_RELATORIOS.md](docs/CONFERENCIA_RELATORIOS.md) | `GET /api/relatorios/ambiental`, `/co2` e `/co2.csv`, com filtros | `test_relatorios.py`, `test_fluxo.py` |
| RF09 Dashboard | Implementado | `GET /api/dashboard` + tela com Recharts | `test_relatorios.py`, `test_fluxo.py` |
| RNF Operação e monitoramento | Implementado | logs JSON, `/api/health/pronto`, `/api/monitoramento`, `python -m app.verificar_restauracao` ([docs/OPERACAO_MONITORAMENTO.md](docs/OPERACAO_MONITORAMENTO.md)) | `test_operacao.py`, `test_conexao.py` |
| RNF01 Imutabilidade | Implementado | 10 triggers em `02_ajustes_aplicacao.sql`; `SQLSTATE 45000` vira HTTP 409 | `test_imutabilidade_hash.py` |
| RNF02 Segurança | Implementado | bcrypt, JWT, RBAC, rate limit, CORS, cabeçalhos, Pydantic, usuário MySQL restrito | `test_auth_seguranca.py` |
| RNF03 OCI | Preparado, **não implantado** | `docker-compose.oci.yml`, [docs/deploy-oci.md](docs/deploy-oci.md) | — |
| RNF04 Backup e recuperação | Pendente (responsável pelo banco); API reconecta sozinha | `pool_pre_ping`/`pool_recycle`, 503 `BANCO_INDISPONIVEL` | — |
| RNF05 Monitoramento | Parcial | Logs por requisição (`X-Request-ID`), `GET /api/health` e `GET /api/health/banco` (pool, schema, privilégios); monitoramento de consultas é do responsável pelo banco | `test_conexao.py` |

Veja a pasta [`docs/`](docs/) para os detalhes.
