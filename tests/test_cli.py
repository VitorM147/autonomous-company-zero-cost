"""Subscription CLIs are subprocess lists. Mock output is labeled as simulated."""

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from company_os.config import reload_settings
from company_os.engine import resolve_provider_name
from company_os.models import Agent
from company_os.providers import (
    BillingGuard,
    ClaudeCodeProvider,
    MockProvider,
    ProviderUnavailable,
    _run_cli,
)


def _task(**payload):
    return SimpleNamespace(
        title="revisar",
        body="corpo",
        untrusted=False,
        project_key="default",
        payload=payload,
        max_runtime_seconds=5,
    )


def _install(directory: Path, name: str, script: str) -> None:
    path = directory / name
    path.write_text(script, encoding="utf-8")
    path.chmod(0o755)


def test_mock_output_is_labeled_simulated():
    provider = MockProvider("mock")
    task = _task()
    complete = provider.run(system_prompt="sistema", task=task, agent=None)
    assert complete.summary.startswith("[SIMULADO]")
    assert "Nenhum modelo externo" in complete.summary
    assert "entrega comercial" in complete.summary
    for action in ("delegate", "fail", "quota"):
        scripted = _task(script={"action": action, "to": "cto", "error": "falha simulada"})
        result = provider.run(system_prompt="sistema", task=scripted, agent=None)
        assert result.summary.startswith("[SIMULADO]")
        if result.error:
            assert result.error.startswith("[SIMULADO]")


def test_subscription_mode_does_not_select_mock(db, monkeypatch):
    monkeypatch.setenv("COMPANY_OS_PROVIDER_MODE", "subscription")
    monkeypatch.setenv("COMPANY_OS_DEV_MODE", "1")
    monkeypatch.setenv("COMPANY_OS_OWNER_TOKEN", "test-owner-token")
    reload_settings()
    try:
        agent = db.get(Agent, "ceo")
        assert agent.intended_provider == "claude_code"
        assert resolve_provider_name(agent, None) == "claude_code"
    finally:
        monkeypatch.setenv("COMPANY_OS_PROVIDER_MODE", "mock")
        reload_settings()


def test_missing_cli_is_a_clear_error(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    with pytest.raises(ProviderUnavailable) as caught:
        ClaudeCodeProvider().run(system_prompt="s", task=_task(), agent=SimpleNamespace(id="ceo"))
    message = str(caught.value)
    assert "não está instalado" in message
    assert "test-owner-token" not in message


def test_cli_timeout_limit_redaction_and_no_shell(tmp_path, monkeypatch):
    marker = tmp_path / "pwned"
    _install(
        tmp_path,
        "claude",
        "#!/bin/sh\n"
        "if [ -n \"$COMPANY_OS_OWNER_TOKEN\" ] || [ -n \"$ANTHROPIC_API_KEY\" ]; then\n"
        "  echo LEAKED\n"
        "fi\n"
        "printf '%s\\n' \"$1\" \"$2\" \"$3\"\n",
    )
    env = os.environ.copy()
    env["PATH"] = str(tmp_path)
    env["COMPANY_OS_OWNER_TOKEN"] = "test-owner-token"
    env["ANTHROPIC_API_KEY"] = "sk-shouldnotappearinthelog12345"
    prompt = f"; touch {marker}; $(touch {marker})"
    result = _run_cli(["claude", "-p", prompt], env, timeout=5, provider="claude_code")
    assert result.kind == "complete"
    assert "LEAKED" not in result.summary
    assert "sk-shouldnotappearinthelog12345" not in result.summary
    assert prompt in result.summary
    assert not marker.exists()

    _install(tmp_path, "claude", "#!/bin/sh\necho sk-abcdefghijklmnopqrstuvwxyz\n")
    redacted = _run_cli(["claude", "-p", "ok"], env, timeout=5, provider="claude_code")
    assert "sk-abcdefghijklmnopqrstuvwxyz" not in redacted.summary
    assert "[REDACTED]" in redacted.summary

    _install(tmp_path, "claude", "#!/bin/sh\necho 'usage limit reached' >&2\nexit 1\n")
    quota = _run_cli(["claude", "-p", "ok"], env, timeout=5, provider="claude_code")
    assert quota.kind == "quota"

    _install(tmp_path, "claude", "#!/bin/sh\necho 'rate limit' \nexit 0\n")
    limited = _run_cli(["claude", "-p", "ok"], env, timeout=5, provider="claude_code")
    assert limited.kind == "quota"

    _install(tmp_path, "claude", "#!/bin/sh\n/bin/sleep 5\n")
    timed = _run_cli(["claude", "-p", "ok"], env, timeout=1, provider="claude_code")
    assert timed.kind == "fail"
    assert "excedeu" in timed.error

    _install(tmp_path, "claude", "#!/bin/sh\necho nope >&2\nexit 2\n")
    failed = _run_cli(["claude", "-p", "ok"], env, timeout=5, provider="claude_code")
    assert failed.kind == "fail"


def test_billing_guard_still_blocks_before_exec(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-notarealkey1234567890")
    monkeypatch.delenv("COMPANY_OS_ALLOW_API_BILLING", raising=False)
    with pytest.raises(BillingGuard):
        ClaudeCodeProvider().run(system_prompt="s", task=_task(), agent=SimpleNamespace(id="ceo"))
