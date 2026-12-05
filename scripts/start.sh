#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -f .env ]; then
  echo "Falta .env. Rode python3 scripts/generate_env.py antes do compose."
  exit 1
fi
docker compose up -d --wait
echo "Escritório em http://127.0.0.1:8741"
echo "Modo do container: mock. Para Codex/Claude, rode o app no host. Veja RUNBOOK.md."
