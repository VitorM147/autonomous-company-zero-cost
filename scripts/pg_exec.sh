#!/usr/bin/env bash
# Run a Postgres client inside the compose service.
# The password is the one already set on that container (POSTGRES_PASSWORD).
# Usage: scripts/pg_exec.sh pg_dump -h 127.0.0.1 -p 54329 -U company -d companyos
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker compose exec -T postgres \
  sh -c 'export PGPASSWORD="$POSTGRES_PASSWORD"; exec "$@"' sh "$@"
