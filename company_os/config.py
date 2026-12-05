"""Runtime settings. Financial and security rules are not loaded from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str) -> str:
    value = os.environ.get(name)
    return default if value is None or value == "" else value


@dataclass(frozen=True)
class Settings:
    database_url: str
    owner_token: str
    provider_mode: str  # mock | subscription
    worker_enabled: bool
    max_concurrency: int
    max_runtime_seconds: int
    max_attempts: int
    max_depth: int
    provider_hourly_limit: int
    quota_pause_seconds: int
    poll_seconds: int
    exchange_root: str
    host: str
    port: int

    @property
    def subscription_mode(self) -> bool:
        return self.provider_mode == "subscription"


def load_settings() -> Settings:
    raw_concurrency = int(_env("COMPANY_OS_MAX_CONCURRENCY", "1"))
    # Low concurrency is a hard safety property of this release.
    max_concurrency = 1 if raw_concurrency < 1 else 2 if raw_concurrency > 2 else raw_concurrency
    mode = _env("COMPANY_OS_PROVIDER_MODE", "mock")
    if mode not in {"mock", "subscription"}:
        mode = "mock"
    return Settings(
        database_url=_env(
            "DATABASE_URL",
            "postgresql+psycopg://company:company@127.0.0.1:54329/companyos",
        ),
        owner_token=_env("COMPANY_OS_OWNER_TOKEN", "local-owner-token"),
        provider_mode=mode,
        worker_enabled=_env("COMPANY_OS_WORKER", "0") == "1",
        max_concurrency=max_concurrency,
        max_runtime_seconds=int(_env("COMPANY_OS_MAX_RUNTIME_SECONDS", "900")),
        max_attempts=int(_env("COMPANY_OS_MAX_ATTEMPTS", "3")),
        max_depth=int(_env("COMPANY_OS_MAX_DEPTH", "4")),
        provider_hourly_limit=int(_env("COMPANY_OS_HOURLY_LIMIT", "6")),
        quota_pause_seconds=int(_env("COMPANY_OS_QUOTA_PAUSE_SECONDS", "3600")),
        poll_seconds=int(_env("COMPANY_OS_POLL_SECONDS", "5")),
        exchange_root=_env("COMPANY_OS_EXCHANGE_ROOT", "."),
        host=_env("COMPANY_OS_HOST", "127.0.0.1"),
        port=int(_env("COMPANY_OS_PORT", "8741")),
    )


settings = load_settings()


def reload_settings() -> Settings:
    global settings
    settings = load_settings()
    return settings
