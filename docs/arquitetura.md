# Arquitetura

```
┌───────────────┐   HTTPS/JSON   ┌────────────────────┐   SQL (PyMySQL)   ┌──────────┐
│ React (SPA)   │ ─────────────► │ FastAPI + Uvicorn  │ ────────────────► │ MySQL 8  │
│ Nginx :80     │   /api/*       │ SQLAlchemy 2       │                   │ (OCI)    │
└───────────────┘                └────────────────────┘                   └──────────┘
```

## Backend (`backend/app`)

| Módulo | Responsabilidade |
|---|---|
| `config/settings.py` | Configuração via variáveis de ambiente / `.env` (`pydantic-settings` + `python-dotenv`) |
| `core/database.py` | Engine/sessões SQLAlchemy (pool com `pre_ping`) |

| `core/hashing.py` | Serialização canônica e SHA-256 dos registros protegidos |
| `auth/` | Senhas (bcrypt), JWT, `usuario_atual` e `exigir_perfis` |
| `core/erros.py` | Erros de domínio convertidos em HTTP (`{"detail", "codigo"}`) |
| `models/` | Mapeamento ORM das tabelas (schema provisório), um módulo por domínio |
| `schemas/` | Contratos de entrada/saída (Pydantic v2), um módulo por domínio |
| `repositories/` | Consultas reutilizáveis (usuários, projetos, créditos) |
| `services/ledger.py` | Cadeia de HASH e auditoria de integridade |
| `routes/*` | Endpoints REST por domínio |
| `seed.py` | Dados de demonstração |

## Ciclo de vida do crédito

```
 VENDEDOR gera          AUDITOR valida            VENDEDOR oferta        COMPRADOR compra
 ─────────────► PENDENTE ───────────► VALIDADO ───(a_venda=true)───► VENDIDO (proprietário = comprador)
                            └────────► REJEITADO (fim)
```

- Um crédito é validado **uma única vez** (`UNIQUE(validacoes.credito_id)`).
- Um crédito é vendido **uma única vez** (`UNIQUE(transacoes.credito_id)`), e um crédito `VENDIDO` não volta a ser ofertado (trigger + regra na API).

## Integridade por HASH (RF07)

> **Padrão provisório.** O algoritmo, os campos e o formato abaixo foram usados no protótipo e ainda precisam ser definidos em conjunto com o responsável pelo banco (regra 8 do `PROJECT_CONTEXT.md`).

1. Cada registro protegido (crédito, validação, transação) recebe `hash_registro = SHA-256(JSON canônico dos campos imutáveis)`.
2. Um elo é adicionado em `registros_hash` com `hash_atual = SHA-256(hash_anterior + hash_registro)`, formando uma cadeia (o primeiro elo usa 64 zeros).
3. A auditoria percorre a cadeia, recalcula todos os HASHES a partir dos dados atuais e aponta:
   - dados alterados (HASH recalculado ≠ armazenado);
   - quebra de encadeamento (elo removido/inserido/alterado);
   - registros protegidos sem elo na cadeia.
4. O resultado é gravado (imutável) em `auditorias_hash`.

Assim, mesmo que alguém com privilégios no banco desative os triggers e altere dados, a auditoria em código detecta a adulteração (coberto em `tests/test_imutabilidade_hash.py`).

## Frontend (`frontend/src`)

- `services/api.ts`: cliente HTTP (token Bearer, tratamento de erros, download de CSV); `services/<domínio>.ts`: chamadas de cada recurso.
- `components/ui/`: componentes visuais reutilizáveis; `components/creditos/`: modais de geração, validação, oferta e compra.
- `components/AuthProvider.tsx` + `hooks/useAuth.ts`: contexto de autenticação e verificação de perfis.
- `hooks/useApi.ts`: carregamento de dados da API.
- `layouts/AppLayout.tsx`: navegação lateral filtrada por perfil.
- `types/`: tipos TypeScript dos contratos da API; `utils/format.ts`: formatação.
- `pages/`: Login, Registro, Dashboard, Projetos, ProjetoFormulario, ProjetoDetalhes, Creditos, CreditoDetalhes, Mercado, Transacoes, Auditoria, Integridade, Relatorios e Usuarios (rotas e perfis no `PROJECT_CONTEXT.md`).

## Perfis e permissões

| Ação | Admin | Vendedor | Comprador | Auditor |
|---|:-:|:-:|:-:|:-:|
| Gerenciar usuários | ✔ | | | |
| Criar/editar projetos | ✔ (todos) | ✔ (próprios) | | |
| Registrar geração de créditos | ✔ | ✔ (próprios projetos) | | |
| Validar créditos | | | | ✔ |
| Ofertar / retirar oferta | ✔ (próprios) | ✔ (próprios) | | |
| Comprar créditos | | | ✔ | |
| Ver transações | todas | próprias | próprias | todas |
| Executar auditoria de HASH | ✔ | | | ✔ |
| Verificar um registro, relatórios, dashboard | ✔ | ✔ | ✔ | ✔ |
