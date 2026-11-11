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
| `core/config.py` | Configuração via variáveis de ambiente (`pydantic-settings`) |
| `core/database.py` | Engine/sessões SQLAlchemy (pool com `pre_ping`) |
| `core/security.py` | bcrypt e JWT (HS256) |
| `core/hashing.py` | Serialização canônica e SHA-256 dos registros protegidos |
| `models.py` | Mapeamento ORM das tabelas |
| `schemas.py` | Contratos de entrada/saída (Pydantic v2) |
| `deps.py` | Autenticação (`usuario_atual`) e autorização (`exigir_perfis`) |
| `services/ledger.py` | Cadeia de HASH e auditoria de integridade |
| `routers/*` | Endpoints REST por domínio |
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

- `lib/api.ts`: cliente HTTP (token Bearer, tratamento de erros, download de CSV).
- `lib/auth.tsx`: contexto de autenticação e verificação de perfis.
- `components/Layout.tsx`: navegação lateral filtrada por perfil.
- `pages/`: Dashboard, Projetos, Créditos, Mercado, Transações, Auditoria, Relatórios, Usuários, Login e Registro.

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
