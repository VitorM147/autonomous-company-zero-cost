#!/usr/bin/env bash
# Restaura um dump por cima do banco local. Destrutivo.
set -euo pipefail
cd "$(dirname "$0")/.."
dump="${1:-}"
if [ -z "$dump" ] || [ ! -f "$dump" ]; then
  echo "Uso: CONFIRM=yes ./scripts/restore.sh backups/arquivo.sql"
  exit 1
fi
if [ "${CONFIRM:-}" != "yes" ]; then
  echo "Recusado. Defina CONFIRM=yes para substituir o banco companyos."
  exit 1
fi
docker compose up -d postgres --wait
docker compose exec -T postgres psql -h 127.0.0.1 -p 54329 -U company -d companyos -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
docker compose exec -T postgres psql -h 127.0.0.1 -p 54329 -U company -d companyos < "$dump"
echo "Restaurado a partir de $dump. Suba o app de novo com ./scripts/start.sh"
