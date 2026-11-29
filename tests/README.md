# tests/

Testes que envolvem **mais de um serviço** (frontend + backend + banco). Os testes de cada parte ficam junto do código:

- Backend (integração e segurança, pytest + MySQL real): `backend/tests/`
- Frontend (lint e checagem de tipos/build): `npm run lint` e `npm run build` em `frontend/`

## Smoke test do ambiente Docker

Com o ambiente no ar (`docker compose up -d --build`):

```bash
./tests/smoke.sh                       # usa http://localhost:8000 e http://localhost:8080
API_URL=http://host:8000 WEB_URL=http://host ./tests/smoke.sh
```

O script confere `GET /health` da API (inclusive a conexão com o banco), o carregamento do frontend e o proxy `/api` do Nginx.
