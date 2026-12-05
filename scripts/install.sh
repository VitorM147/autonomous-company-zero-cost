#!/usr/bin/env bash
# Prepara o ambiente local. Não faz login em Claude, Codex ou Grok.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "Conferindo ferramentas. Nada será instalado além do que o Docker já puxar no start."
missing=0
for cmd in docker python3; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Falta $cmd"
    missing=1
  fi
done
if ! docker compose version >/dev/null 2>&1; then
  echo "Falta docker compose"
  missing=1
fi
if [ "$missing" -ne 0 ]; then
  echo "Instale o que falta no WSL (Docker Engine) e rode de novo. Este script não baixa CLI de assinatura."
  exit 1
fi
if [ ! -f .env ]; then
  cp .env.example .env
  echo "Criei .env a partir de .env.example. Troque COMPANY_OS_OWNER_TOKEN antes de expor a máquina."
fi
docker compose build
echo "Imagem pronta. Próximo passo: ./scripts/start.sh"
