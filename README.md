# CarbonTrace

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
| `database/` | Artefatos do banco. Hoje contém apenas o **schema provisório** `init.sql`, usado no protótipo e nos testes. **Não é o banco oficial** (ver [`database/README.md`](database/README.md)) |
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
| `DATABASE_HOST` / `DATABASE_PORT` / `DATABASE_NAME` / `DATABASE_USER` / `DATABASE_PASSWORD` | Conexão MySQL. O usuário `root` é recusado pela API |
| `CORS_ORIGINS`, `JWT_EXPIRATION_MINUTES`, `ADMIN_EMAIL`, `ADMIN_SENHA`, `MYSQL_ROOT_PASSWORD` | Opcionais (ver comentários no `.env.example`) |
| `VITE_API_URL`, `VITE_MODO_DEMONSTRACAO` | Frontend (build): URL da API (padrão `/api`) e aviso de dados fictícios (padrão ativo; `false` desativa) |

O backend lê as variáveis do ambiente ou do arquivo `.env` (na raiz ou em `backend/`).

## Executando com Docker

```bash
docker compose up -d --build
./tests/smoke.sh                                  # confere API, banco, frontend e proxy
docker compose exec backend python -m app.seed    # (opcional) dados FICTÍCIOS de demonstração
```

- Aplicação: http://localhost:8080
- API / Swagger: http://localhost:8000/api/docs · Health: http://localhost:8000/health
- Administrador inicial em `development`: `admin@carbontrace.com` / `Admin@12345` (defina `ADMIN_SENHA` no `.env`)
- Usuários do seed (**dados fictícios**, nomes com `[FICTÍCIO]`): `vendedor@demo.com`, `vendedor2@demo.com`, `comprador@demo.com`, `auditor@demo.com`, com senha `Demo@1234`

## Executando em modo desenvolvimento

```bash
docker compose up -d mysql                        # MySQL local com o schema provisório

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
# Backend: integração e segurança contra MySQL real (cria o banco carbontrace_test a partir de database/init.sql)
cd backend
TEST_ADMIN_DATABASE_URL=mysql+pymysql://root:root@localhost:3306/mysql .venv/bin/pytest -q

# Frontend
cd frontend
npm run lint
npm run build
```

O usuário administrativo do MySQL é usado **apenas** para criar/destruir o banco de testes; a API, inclusive nos testes, conecta com um usuário restrito. O GitHub Actions (`.github/workflows/ci.yml`) executa os testes do backend e o lint/build do frontend a cada PR.

## Situação dos requisitos

Situação no **protótipo** (schema provisório). Nenhum requisito é considerado concluído antes da integração com o banco oficial. Evidência = teste automatizado que comprova o comportamento.

| Requisito | Situação | Implementação | Evidência |
|---|---|---|---|
| RF01 Usuários e perfis | Implementado no protótipo | `POST /api/auth/registrar` (Vendedor/Comprador), `POST /api/usuarios` (Admin), JWT + RBAC no backend | `tests/test_auth.py`, `tests/test_seguranca.py` |
| RF02 Projetos | Implementado no protótipo | `/api/projetos` (CRUD, inativação lógica, dono ou Admin) | `tests/test_fluxo.py` |
| RF03 Geração de créditos | Implementado no protótipo | `POST /api/creditos` (status `PENDENTE`, serial único) | `tests/test_fluxo.py` |
| RF04 Compra e venda | Implementado no protótipo | `POST /api/creditos/{id}/oferta`, `POST /api/transacoes` | `tests/test_fluxo.py` |
| RF05 Validação pelo auditor | Implementado no protótipo | `POST /api/creditos/{id}/validar` (uma única vez) | `tests/test_fluxo.py` |
| RF06 Venda única | Implementado no protótipo; depende das restrições do banco oficial | `SELECT … FOR UPDATE` + regra de status na API + `UNIQUE(credito_id)` (schema provisório) | `tests/test_venda_duplicada.py` (inclui compras concorrentes) |
| RF07 Auditoria de HASH | **Padrão provisório**: algoritmo/campos/formato ainda não acordados com o responsável pelo banco | `POST /api/auditoria/hash`, `GET /api/auditoria/verificar/{entidade}/{id}` | `tests/test_imutabilidade_hash.py` |
| RF08 Relatórios de CO₂ | Implementado no protótipo; critérios provisórios em [docs/criterios-co2.md](docs/criterios-co2.md) | `GET /api/relatorios/co2` e `/co2.csv` | `tests/test_fluxo.py` |
| RF09 Dashboard | Implementado no protótipo | `GET /api/dashboard` + tela com Recharts | `tests/test_fluxo.py` |
| RNF01 Imutabilidade | Depende das triggers oficiais do banco; a API traduz `SQLSTATE 45000` em HTTP 409 | Triggers do schema provisório | `tests/test_imutabilidade_hash.py` |
| RNF02 Segurança | Implementado no protótipo | bcrypt, JWT, RBAC, rate limit de login, CORS, cabeçalhos, validação Pydantic | `tests/test_seguranca.py`, [docs/seguranca-e-testes.md](docs/seguranca-e-testes.md) |
| RNF03 OCI | Preparado, **não implantado** | `docker-compose.oci.yml`, [docs/deploy-oci.md](docs/deploy-oci.md) | — |
| RNF04 Backup e recuperação | Pendente (responsável pelo banco; aplicação ainda precisa de teste de reconexão) | `pool_pre_ping`/`pool_recycle` | — |
| RNF05 Monitoramento | Pendente | Apenas `GET /api/health` | — |

Veja a pasta [`docs/`](docs/) para os detalhes.
