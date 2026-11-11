# CarbonTrace

> Antes de contribuir, leia o [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) (regras permanentes do projeto).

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
| `db/init.sql` | **Schema provisório** apenas para o protótipo e os testes. **Não é o banco oficial**: será substituído pelos scripts do responsável de Banco de Dados |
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
- Usuários de demonstração (seed, **dados fictícios**, nomes com prefixo `[FICTÍCIO]`): `vendedor@demo.com`, `vendedor2@demo.com`, `comprador@demo.com`, `auditor@demo.com` — senha `Demo@1234`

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
