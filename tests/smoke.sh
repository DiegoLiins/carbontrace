#!/usr/bin/env bash
# Smoke test do ambiente: API, banco (via /health), frontend e proxy /api do Nginx.
set -euo pipefail
API_URL="${API_URL:-http://localhost:8000}"
WEB_URL="${WEB_URL:-http://localhost:8080}"
falhas=0

checar() {
  local nome="$1" url="$2" esperado="$3"
  local corpo
  if corpo="$(curl -fsS --max-time 10 "$url")" && grep -q "$esperado" <<<"$corpo"; then
    echo "OK    $nome ($url)"
  else
    echo "FALHA $nome ($url)"; falhas=$((falhas + 1))
  fi
}

checar "API /health"            "$API_URL/health"     '"banco":"ok"'
checar "Frontend"               "$WEB_URL/"           '<div id="root">'
checar "Proxy Nginx /api/health" "$WEB_URL/api/health" '"status":"ok"'

exit "$falhas"
