#!/usr/bin/env bash
# Diagnóstico. Não instala nada e não chama modelo.
set -u
echo "=== autonomous-company-zero-cost inspect (linux/wsl) ==="
date -u +"UTC %Y-%m-%dT%H:%M:%SZ" 2>/dev/null || date -u
echo
echo "-- sistema --"
uname -a 2>/dev/null || echo "uname ausente"
if [ -r /proc/cpuinfo ]; then
  echo "cpu: $(grep -c ^processor /proc/cpuinfo) processadores"
  grep -m1 "model name" /proc/cpuinfo
fi
if [ -r /proc/meminfo ]; then
  grep -E "MemTotal|MemAvailable" /proc/meminfo
fi
df -h / 2>/dev/null || true
echo
check() {
  local name="$1"
  shift
  if command -v "$1" >/dev/null 2>&1; then
    echo "PRESENTE $name: $("$@" 2>&1 | head -n 1)"
  else
    echo "AUSENTE $name"
  fi
}
check git git --version
check docker docker --version
check compose docker compose version
check python python3 --version
check node node --version
check codex codex --version
check claude claude --version
if [ -n "${ANTHROPIC_API_KEY:-}" ] || [ -n "${OPENAI_API_KEY:-}" ] || [ -n "${CODEX_API_KEY:-}" ]; then
  echo "AVISO: há chave de API no ambiente. O estúdio recusa chamar o CLI assim, para não trocar a assinatura por cobrança."
else
  echo "Nenhuma chave de API óbvia no ambiente deste shell."
fi
echo "WSL_DISTRO_NAME=${WSL_DISTRO_NAME:-não definido}"
echo "Fim. Ausência não é falha deste script."
