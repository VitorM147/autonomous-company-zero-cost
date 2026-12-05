"""Runtime settings. Financial and security rules are not loaded from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import unquote, urlparse


class ConfigError(RuntimeError):
    """The process must not start with this configuration."""


_DEV_DATABASE_URL = "postgresql+psycopg://company:company@127.0.0.1:54329/companyos"

# Values that used to ship as defaults, plus the placeholders in .env.example.
_TOKEN_FRAGMENTS = (
    "local-owner-token",
    "test-owner-token",
    "changeme",
    "change-me",
    "change_me",
    "placeholder",
    "your-token",
    "replace-me",
    "owner-token",
    "troque",
    "substitua",
)

_WEAK_PASSWORDS = {
    "",
    "company",
    "postgres",
    "password",
    "secret",
    "admin",
    "changeme",
    "change-me",
}

_PASSWORD_FRAGMENTS = ("troque", "substitua", "changeme", "placeholder", "replace-me")

_POSTGRES_SCHEMES = {"postgresql", "postgresql+psycopg", "postgres"}
_PROVIDER_MODES = {"mock", "subscription"}

MIN_OWNER_TOKEN_LENGTH = 24
MAX_OWNER_TOKEN_LENGTH = 512
MIN_DATABASE_PASSWORD_LENGTH = 16


def _raw(name: str) -> str | None:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return None
    return value


def _env(name: str, default: str) -> str:
    value = _raw(name)
    return default if value is None else value


def dev_mode() -> bool:
    """Explicit test/dev opt-in. Production compose must not set this."""
    return _raw("COMPANY_OS_DEV_MODE") == "1"


def _token_is_placeholder(token: str) -> bool:
    folded = token.casefold()
    return any(fragment in folded for fragment in _TOKEN_FRAGMENTS)


def _validate_owner_token(token: str | None, *, dev: bool) -> str:
    if token is None:
        raise ConfigError(
            "COMPANY_OS_OWNER_TOKEN ausente. O processo não sobe sem um token do presidente. "
            "Gere um com `python3 scripts/generate_env.py` ou `openssl rand -base64 32`. "
            "A suíte de testes define COMPANY_OS_DEV_MODE=1."
        )
    if dev:
        return token
    if (
        len(token) < MIN_OWNER_TOKEN_LENGTH
        or len(token) > MAX_OWNER_TOKEN_LENGTH
        or _token_is_placeholder(token)
        or len(set(token)) < 8
    ):
        raise ConfigError(
            "COMPANY_OS_OWNER_TOKEN recusado. Use um valor aleatório com pelo menos "
            f"{MIN_OWNER_TOKEN_LENGTH} caracteres. Placeholders como local-owner-token, "
            "test-owner-token e os textos de .env.example não sobem o processo. "
            "Gere outro com `python3 scripts/generate_env.py` ou `openssl rand -base64 32`. "
            "COMPANY_OS_DEV_MODE=1 existe só para a suíte de testes."
        )
    return token


def _password_is_weak(password: str) -> bool:
    folded = password.casefold()
    if folded in _WEAK_PASSWORDS or len(password) < MIN_DATABASE_PASSWORD_LENGTH:
        return True
    return any(fragment in folded for fragment in _PASSWORD_FRAGMENTS)


def _validate_provider_mode(mode: str | None) -> str:
    if mode is None:
        raise ConfigError(
            "COMPANY_OS_PROVIDER_MODE ausente. Defina mock ou subscription. "
            "mock é simulado: nenhum modelo externo é chamado e a saída não é entrega comercial. "
            "subscription usa os CLIs de assinatura já autenticados no host. "
            "Não há modo implícito."
        )
    normalized = mode.strip().lower()
    if normalized not in _PROVIDER_MODES:
        raise ConfigError(
            f"COMPANY_OS_PROVIDER_MODE={mode!r} inválido. Use mock ou subscription. "
            "Um valor desconhecido não é convertido para mock."
        )
    return normalized


def _validate_database_url(url: str | None, *, dev: bool) -> str:
    if url is None:
        if dev:
            return _DEV_DATABASE_URL
        raise ConfigError(
            "DATABASE_URL ausente. Não há senha padrão de Postgres. "
            "Gere o .env com `python3 scripts/generate_env.py`."
        )
    parsed = urlparse(url)
    if parsed.scheme not in _POSTGRES_SCHEMES:
        raise ConfigError("DATABASE_URL precisa ser uma URL PostgreSQL (postgresql+psycopg://...).")
    if dev:
        return url
    password = unquote(parsed.password or "")
    if _password_is_weak(password):
        raise ConfigError(
            "DATABASE_URL usa senha ausente, curta ou conhecida (por exemplo company). "
            "Gere outra com `python3 scripts/generate_env.py`. "
            "COMPANY_OS_DEV_MODE=1 existe só para a suíte de testes."
        )
    return url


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
    dev_mode: bool
    cookie_secure: bool

    @property
    def subscription_mode(self) -> bool:
        return self.provider_mode == "subscription"


def load_settings() -> Settings:
    dev = dev_mode()
    raw_concurrency = int(_env("COMPANY_OS_MAX_CONCURRENCY", "1"))
    # Low concurrency is a hard safety property of this release.
    max_concurrency = 1 if raw_concurrency < 1 else 2 if raw_concurrency > 2 else raw_concurrency
    return Settings(
        database_url=_validate_database_url(_raw("DATABASE_URL"), dev=dev),
        owner_token=_validate_owner_token(_raw("COMPANY_OS_OWNER_TOKEN"), dev=dev),
        provider_mode=_validate_provider_mode(_raw("COMPANY_OS_PROVIDER_MODE")),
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
        dev_mode=dev,
        cookie_secure=_env("COMPANY_OS_COOKIE_SECURE", "0") == "1",
    )


settings = load_settings()


def reload_settings() -> Settings:
    global settings
    settings = load_settings()
    return settings
