#!/usr/bin/env python3
"""Write a .env with random Postgres password and owner token.

Does not print the secrets. Refuses to overwrite an existing .env unless --force.
"""

from __future__ import annotations

import argparse
import os
import secrets
import stat
import sys
from pathlib import Path


def _line(key: str, value: str) -> str:
    return f"{key}={value}\n"


def build_env() -> str:
    password = secrets.token_urlsafe(24)
    token = secrets.token_urlsafe(32)
    parts = [
        "# Gerado por scripts/generate_env.py. Não commitar.\n",
        _line("POSTGRES_PASSWORD", password),
        _line("COMPANY_OS_OWNER_TOKEN", token),
        _line("COMPANY_OS_PROVIDER_MODE", "mock"),
        _line("COMPANY_OS_WORKER", "1"),
        _line("COMPANY_OS_MAX_CONCURRENCY", "1"),
        _line("COMPANY_OS_HOURLY_LIMIT", "6"),
        _line("COMPANY_OS_MAX_RUNTIME_SECONDS", "900"),
        _line("COMPANY_OS_POLL_SECONDS", "5"),
        "# Não defina COMPANY_OS_DEV_MODE fora da suíte de testes.\n",
        "# Não defina ANTHROPIC_API_KEY, OPENAI_API_KEY, CODEX_API_KEY nem XAI_API_KEY.\n",
    ]
    return "".join(parts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Gera .env com segredos aleatórios.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="substitui um .env existente",
    )
    parser.add_argument(
        "--path",
        default=".env",
        help="arquivo de saída (padrão: .env)",
    )
    args = parser.parse_args(argv)
    path = Path(args.path)
    if path.exists() and not args.force:
        print(f"{path} já existe. Use --force para substituir.", file=sys.stderr)
        return 1
    path.write_text(build_env(), encoding="utf-8")
    os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    print(f"Escrevi {path} com senha e token aleatórios. Não faça commit desse arquivo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
