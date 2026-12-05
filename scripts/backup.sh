#!/usr/bin/env bash
# pg_dump mais uma cópia dos arquivos de configuração versionados.
# Não copia .env, a menos que o presidente passe --include-env de propósito.
set -euo pipefail
cd "$(dirname "$0")/.."
include_env=0
if [ "${1:-}" = "--include-env" ]; then
  include_env=1
fi
mkdir -p backups
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
sql="backups/companyos-${stamp}.sql"
"$(dirname "$0")/pg_exec.sh" pg_dump -h 127.0.0.1 -p 54329 -U company -d companyos > "$sql"
manifest="backups/companyos-${stamp}.manifest.txt"
{
  echo "stamp=$stamp"
  echo "sql=$sql"
  find agents squads experiments schemas plugins config docker-compose.yml Dockerfile requirements.in requirements.txt -type f | sort
} > "$manifest"
if [ "$include_env" -eq 1 ] && [ -f .env ]; then
  cp .env "backups/companyos-${stamp}.env"
  echo "AVISO: o .env foi copiado para backups/. Não faça commit dessa pasta."
fi
echo "Backup em $sql"
