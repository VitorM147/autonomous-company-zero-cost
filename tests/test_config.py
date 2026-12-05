"""Startup must refuse missing or known secrets unless test mode is explicit."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from company_os.config import ConfigError, load_settings

ROOT = Path(__file__).resolve().parents[1]
STRONG_TOKEN = "chave-local-do-estudio-9f3a7c2e"
STRONG_PASSWORD = "senha-local-do-estudio-9f3a7c2e"
STRONG_URL = f"postgresql+psycopg://company:{STRONG_PASSWORD}@127.0.0.1:54329/companyos"


def _base_env() -> dict[str, str]:
    return {
        "PATH": os.environ["PATH"],
        "PYTHONPATH": str(ROOT),
        "HOME": os.environ.get("HOME", "/tmp"),
        "LANG": os.environ.get("LANG", "C.UTF-8"),
    }


def _import_config(extra: dict[str, str]) -> subprocess.CompletedProcess[str]:
    env = _base_env()
    env.update(extra)
    return subprocess.run(
        [sys.executable, "-c", "import company_os.config"],
        env=env,
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_import_refuses_missing_owner_token():
    result = _import_config(
        {
            "DATABASE_URL": STRONG_URL,
            "COMPANY_OS_PROVIDER_MODE": "mock",
        }
    )
    assert result.returncode != 0
    assert "COMPANY_OS_OWNER_TOKEN" in result.stderr


def test_import_refuses_known_placeholder_token():
    result = _import_config(
        {
            "DATABASE_URL": STRONG_URL,
            "COMPANY_OS_OWNER_TOKEN": "local-owner-token",
            "COMPANY_OS_PROVIDER_MODE": "mock",
        }
    )
    assert result.returncode != 0
    assert "COMPANY_OS_OWNER_TOKEN" in result.stderr


def test_import_refuses_missing_provider_mode():
    result = _import_config(
        {
            "DATABASE_URL": STRONG_URL,
            "COMPANY_OS_OWNER_TOKEN": STRONG_TOKEN,
        }
    )
    assert result.returncode != 0
    assert "COMPANY_OS_PROVIDER_MODE" in result.stderr


def test_unknown_provider_mode_is_not_silent_mock(monkeypatch):
    monkeypatch.setenv("COMPANY_OS_DEV_MODE", "1")
    monkeypatch.setenv("COMPANY_OS_OWNER_TOKEN", "test-owner-token")
    monkeypatch.setenv("DATABASE_URL", STRONG_URL)
    monkeypatch.setenv("COMPANY_OS_PROVIDER_MODE", "real")
    with pytest.raises(ConfigError):
        load_settings()


def test_import_accepts_strong_token():
    result = _import_config(
        {
            "DATABASE_URL": STRONG_URL,
            "COMPANY_OS_OWNER_TOKEN": STRONG_TOKEN,
            "COMPANY_OS_PROVIDER_MODE": "mock",
        }
    )
    assert result.returncode == 0, result.stderr


def test_load_settings_rejects_placeholders(monkeypatch):
    monkeypatch.delenv("COMPANY_OS_DEV_MODE", raising=False)
    monkeypatch.setenv("DATABASE_URL", STRONG_URL)
    monkeypatch.setenv("COMPANY_OS_PROVIDER_MODE", "mock")
    for token in (
        "local-owner-token",
        "test-owner-token",
        "short-token",
        "TROQUE_ESTE_TOKEN_POR_UM_ALEATORIO",
        "aaaaaaaaaaaaaaaaaaaaaaaa",
    ):
        monkeypatch.setenv("COMPANY_OS_OWNER_TOKEN", token)
        with pytest.raises(ConfigError):
            load_settings()


def test_load_settings_rejects_default_database_password(monkeypatch):
    monkeypatch.delenv("COMPANY_OS_DEV_MODE", raising=False)
    monkeypatch.setenv("COMPANY_OS_OWNER_TOKEN", STRONG_TOKEN)
    monkeypatch.setenv("COMPANY_OS_PROVIDER_MODE", "mock")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://company:company@127.0.0.1:54329/companyos",
    )
    with pytest.raises(ConfigError):
        load_settings()


def test_dev_mode_allows_the_test_token(monkeypatch):
    monkeypatch.setenv("COMPANY_OS_DEV_MODE", "1")
    monkeypatch.setenv("COMPANY_OS_OWNER_TOKEN", "test-owner-token")
    monkeypatch.setenv("COMPANY_OS_PROVIDER_MODE", "mock")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://company:company@127.0.0.1:54329/companyos_test",
    )
    loaded = load_settings()
    assert loaded.owner_token == "test-owner-token"
    assert loaded.dev_mode is True


def test_generate_env_writes_usable_secrets(tmp_path):
    destination = tmp_path / ".env"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_env.py"), "--path", str(destination)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    text = destination.read_text(encoding="utf-8")
    assert "local-owner-token" not in text
    assert "POSTGRES_PASSWORD=company\n" not in text
    assert "TROQUE_" not in text
    values = {}
    for line in text.splitlines():
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value
    assert values["POSTGRES_PASSWORD"] not in result.stdout
    assert values["COMPANY_OS_OWNER_TOKEN"] not in result.stdout
    assert values["POSTGRES_PASSWORD"] not in result.stderr
    assert values["COMPANY_OS_OWNER_TOKEN"] not in result.stderr
    mode = destination.stat().st_mode & 0o777
    assert mode == 0o600
    loaded = load_settings_from(values)
    assert len(loaded.owner_token) >= 24


def load_settings_from(values: dict[str, str]):
    env = _base_env()
    env["DATABASE_URL"] = (
        "postgresql+psycopg://company:"
        + values["POSTGRES_PASSWORD"]
        + "@127.0.0.1:54329/companyos"
    )
    env["COMPANY_OS_OWNER_TOKEN"] = values["COMPANY_OS_OWNER_TOKEN"]
    env["COMPANY_OS_PROVIDER_MODE"] = values["COMPANY_OS_PROVIDER_MODE"]
    code = "from company_os.config import load_settings; print(load_settings().owner_token)"
    result = subprocess.run(
        [sys.executable, "-c", code],
        env=env,
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == values["COMPANY_OS_OWNER_TOKEN"]
    return type("Loaded", (), {"owner_token": result.stdout.strip()})()


def test_generate_env_refuses_to_overwrite(tmp_path):
    destination = tmp_path / ".env"
    destination.write_text("keep\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_env.py"), "--path", str(destination)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert destination.read_text(encoding="utf-8") == "keep\n"


def test_compose_and_example_have_no_usable_defaults():
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "local-owner-token" not in compose
    assert ":-company" not in compose
    assert "POSTGRES_PASSWORD:?" in compose.replace(" ", "") or "${POSTGRES_PASSWORD:?" in compose
    assert "${COMPANY_OS_OWNER_TOKEN:?" in compose
    assert "local-owner-token" not in example
    assert "POSTGRES_PASSWORD=company" not in example
    assert "python3 scripts/generate_env.py" in example
    assert "openssl rand -base64 32" in example
