#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose stop
echo "Containers parados. O volume do Postgres foi mantido."
