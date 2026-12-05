#!/usr/bin/env bash
# Sobe o compose, grava uma linha, reinicia o Postgres e lê a linha de volta.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose up -d postgres --wait
docker compose exec -T postgres psql -h 127.0.0.1 -p 54329 -U company -d companyos -v ON_ERROR_STOP=1 <<'SQL'
CREATE TABLE IF NOT EXISTS persist_probe (
  id integer primary key,
  note text not null
);
INSERT INTO persist_probe (id, note)
VALUES (1, 'sobreviveu ao restart')
ON CONFLICT (id) DO UPDATE SET note = EXCLUDED.note;
SQL
docker compose restart postgres
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if docker compose exec -T postgres pg_isready -h 127.0.0.1 -p 54329 -U company -d companyos >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
note="$(docker compose exec -T postgres psql -h 127.0.0.1 -p 54329 -U company -d companyos -tA -c "SELECT note FROM persist_probe WHERE id = 1;")"
note="$(printf '%s' "$note" | tr -d '\r')"
if [ "$note" != "sobreviveu ao restart" ]; then
  echo "FALHOU: nota lida='$note'"
  exit 1
fi
echo "OK persistência: $note"
