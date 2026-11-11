# CarbonTrace

Plataforma acadêmica de rastreabilidade e comercialização de créditos de carbono: cadastro de usuários e perfis, projetos ambientais, geração e validação de créditos, compra e venda, auditoria de integridade por HASH, relatórios de CO₂ evitado e dashboard.

```
React (Vite + TS + Tailwind + Recharts)  →  FastAPI (SQLAlchemy + PyMySQL)  →  MySQL 8  →  Oracle Cloud (OCI)
```

O frontend **nunca** acessa o MySQL: toda operação passa pela API (`/api`).

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `backend/` | API FastAPI (`app/`), testes de integração e segurança (`tests/`), Dockerfile |
| `frontend/` | SPA React + TypeScript, Nginx para produção |
| `db/init.sql` | **Schema provisório** para desenvolvimento/testes (será substituído pelo script oficial do responsável de Banco de Dados) |
| `docs/` | Documentação técnica (arquitetura, API, contrato de integração, segurança, testes, deploy OCI) |
| `docker-compose.yml` | Ambiente local completo (MySQL + API + Web) |
| `docker-compose.oci.yml` | Implantação da API/Web na OCI com banco externo |

## Executando com Docker (recomendado)

```bash
cp .env.example .env          # ajuste senhas e JWT_SECRET
docker compose up -d --build
docker compose exec backend python -m app.seed   # (opcional) dados de demonstração
```

- Aplicação: http://localhost:8080
- API / Swagger: http://localhost:8000/api/docs
- Administrador inicial: `admin@carbontrace.com` / `Admin@12345` (defina `ADMIN_SENHA` no `.env`)
- Usuários de demonstração (seed): `vendedor@demo.com`, `vendedor2@demo.com`, `comprador@demo.com`, `auditor@demo.com` — senha `Demo@1234`

## Executando em modo desenvolvimento

```bash
docker compose up -d mysql

cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload            # http://localhost:8000/api/docs

cd ../frontend
npm install
npm run dev                              # http://localhost:5173 (proxy /api → :8000)
```

## Testes

Os testes de integração rodam contra um MySQL real, criando o banco `carbontrace_test` a partir de `db/init.sql` (inclusive triggers):

```bash
cd backend
TEST_ADMIN_DATABASE_URL=mysql+pymysql://root:root@localhost:3306/mysql pytest -q
```

O GitHub Actions (`.github/workflows/ci.yml`) executa os testes do backend e o lint/build do frontend a cada PR.

## Requisitos atendidos

| Requisito | Implementação |
|---|---|
| RF01 Usuários e perfis | `POST /api/auth/registrar` (Vendedor/Comprador), `POST /api/usuarios` (Admin cria Auditor/Admin), JWT + RBAC |
| RF02 Projetos | `/api/projetos` (CRUD, inativação lógica, dono ou Admin) |
| RF03 Geração de créditos | `POST /api/creditos` (status `PENDENTE`, serial único, HASH SHA-256) |
| RF04 Compra e venda | `POST /api/creditos/{id}/oferta`, `POST /api/transacoes` |
| RF05 Validação pelo auditor | `POST /api/creditos/{id}/validar` (uma única vez, imutável) |
| RF06 Venda única | `SELECT … FOR UPDATE` + regra de status na API + `UNIQUE(credito_id)` em `transacoes` + trigger |
| RF07 Auditoria de HASH | `POST /api/auditoria/hash` recalcula HASHES e a cadeia; `GET /api/auditoria/verificar/{entidade}/{id}` |
| RF08 Relatórios de CO₂ | `GET /api/relatorios/co2` e `/co2.csv` |
| RF09 Dashboard | `GET /api/dashboard` + tela com gráficos Recharts |
| RNF01 Imutabilidade | Triggers (schema provisório) + tratamento do erro `SQLSTATE 45000` → HTTP 409 |
| RNF02 Segurança | bcrypt, JWT, RBAC, rate limit de login, CORS restrito, cabeçalhos de segurança, validação Pydantic |
| RNF03 OCI | `docker-compose.oci.yml` + [docs/deploy-oci.md](docs/deploy-oci.md) |
| RNF04/RNF05 | Responsabilidade do Banco de Dados (ver [contrato](docs/contrato-integracao.md)) |

Veja a pasta [`docs/`](docs/) para os detalhes.
