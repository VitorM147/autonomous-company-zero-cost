"""Provider adapters.

mock is deterministic and is the only provider the test suite calls.
codex_cli and claude_code shell out only in subscription mode, after billing guards.
grok_exchange writes a markdown file. It never calls the xAI API.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from company_os.injection import build_prompt, redact


class BillingGuard(RuntimeError):
    """Raised when a subscription CLI would be likely to bill an API key."""


class ProviderUnavailable(RuntimeError):
    pass


@dataclass
class ProviderResult:
    kind: str  # complete | delegate | fail | quota | grok_wait
    summary: str = ""
    delegate_to: str | None = None
    child_title: str | None = None
    child_body: str | None = None
    child_script: dict | None = None
    error: str = ""
    units: int = 0
    unit_label: str = "unspecified"


SIMULATED_PREFIX = "[SIMULADO] "


def simulated_text(text: str) -> str:
    """Mark mock output so it cannot be read as a commercial deliverable."""
    if text.startswith(SIMULATED_PREFIX):
        return text
    return SIMULATED_PREFIX + text


def provider_status() -> dict:
    """Public description of the active mode. Safe to show on /health and the login page."""
    from company_os.config import settings as current

    if current.provider_mode == "mock":
        return {
            "provider_mode": "mock",
            "provider_mode_label": "simulado",
            "simulated": True,
            "provider_notice": (
                "Modo simulado (mock). Nenhum modelo externo é chamado. "
                "Texto marcado [SIMULADO] não é entrega comercial."
            ),
        }
    return {
        "provider_mode": "subscription",
        "provider_mode_label": "assinatura",
        "simulated": False,
        "provider_notice": (
            "Modo assinatura. O motor chama os CLIs já autenticados neste host. "
            "Não usa chave de API."
        ),
    }


@dataclass
class MockProvider:
    name: str
    calls: int = 0
    prompts: list = field(default_factory=list)

    def run(self, *, system_prompt: str, task, agent) -> ProviderResult:
        self.calls += 1
        built = build_prompt(
            system_prompt,
            title=task.title,
            body=task.body,
            untrusted=task.untrusted,
            project_key=task.project_key,
        )
        self.prompts.append(built)
        script = (task.payload or {}).get("script") or {"action": "complete"}
        action = script.get("action", "complete")
        if action == "delegate":
            summary = script.get("summary") or (
                f"Encaminhado para {script.get('to')}. Nenhum modelo externo foi chamado."
            )
            return ProviderResult(
                kind="delegate",
                summary=simulated_text(summary),
                delegate_to=script["to"],
                child_title=script.get("child_title") or task.title,
                child_body=script.get("child_body") or task.body,
                child_script=script.get("child_script"),
                units=1,
                unit_label="mock_units",
            )
        if action == "fail":
            return ProviderResult(
                kind="fail",
                error=simulated_text(script.get("error") or "falha simulada"),
                summary=simulated_text("Falha registrada pelo provedor mock. Nenhum modelo externo foi chamado."),
                units=1,
                unit_label="mock_units",
            )
        if action == "quota":
            return ProviderResult(
                kind="quota",
                error=simulated_text("quota esgotada (mock)"),
                summary=simulated_text(
                    "Cota do provedor mock esgotada. Nenhum modelo externo foi chamado."
                ),
                units=0,
                unit_label="mock_units",
            )
        summary = script.get("summary") or (
            "Execução do provedor mock. Nenhum modelo externo foi chamado. "
            "Este texto não é evidência de trabalho de um modelo nem entrega comercial."
        )
        return ProviderResult(
            kind="complete",
            summary=simulated_text(summary),
            units=1,
            unit_label="mock_units",
        )


def scrub_billing_env(env: dict[str, str], names: tuple[str, ...]) -> dict[str, str]:
    return {key: value for key, value in env.items() if key not in names}


def assert_claude_subscription_safe(env: dict[str, str]) -> None:
    if env.get("ANTHROPIC_API_KEY") or env.get("ANTHROPIC_AUTH_TOKEN"):
        if os.environ.get("COMPANY_OS_ALLOW_API_BILLING") != "1":
            raise BillingGuard(
                "ANTHROPIC_API_KEY ou ANTHROPIC_AUTH_TOKEN está definido. "
                "A documentação do Claude Code diz que a chave de API substitui a "
                "assinatura e gera cobrança. A chamada foi recusada."
            )


def assert_codex_subscription_safe(env: dict[str, str]) -> None:
    if env.get("OPENAI_API_KEY") or env.get("CODEX_API_KEY"):
        if os.environ.get("COMPANY_OS_ALLOW_API_BILLING") != "1":
            raise BillingGuard(
                "OPENAI_API_KEY ou CODEX_API_KEY está definido. "
                "A documentação do Codex diz que a chave usa preço de API, não a "
                "franquia do ChatGPT. A chamada foi recusada."
            )


def claude_argv(prompt: str, *, write: bool) -> list[str]:
    # Flags confirmed on https://code.claude.com/docs/en/headless (accessed 2026-12-05):
    # -p, --allowedTools, --output-format. --bare is intentionally absent: that
    # page says bare mode does not use subscription login and needs an API key.
    tools = "Read,Edit,Bash" if write else "Read"
    return ["claude", "-p", prompt, "--output-format", "json", "--allowedTools", tools]


def codex_argv(prompt: str, *, write: bool) -> list[str]:
    # https://learn.chatgpt.com/docs/non-interactive-mode (accessed 2026-12-05):
    # `codex exec` is read-only unless --sandbox workspace-write is set.
    argv = ["codex", "exec"]
    if write:
        argv.extend(["--sandbox", "workspace-write"])
    argv.append(prompt)
    return argv


@dataclass
class ClaudeCodeProvider:
    name: str = "claude_code"

    def run(self, *, system_prompt: str, task, agent) -> ProviderResult:
        env = dict(os.environ)
        assert_claude_subscription_safe(env)
        built = build_prompt(
            system_prompt,
            title=task.title,
            body=task.body,
            untrusted=task.untrusted,
            project_key=task.project_key,
        )
        prompt = built["system"] + "\n\n" + built["data"]
        child_env = scrub_billing_env(env, ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"))
        return _run_cli(
            claude_argv(prompt, write=bool((task.payload or {}).get("allow_write"))),
            child_env,
            timeout=task.max_runtime_seconds,
            provider=self.name,
        )


@dataclass
class CodexCliProvider:
    name: str = "codex_cli"

    def run(self, *, system_prompt: str, task, agent) -> ProviderResult:
        env = dict(os.environ)
        assert_codex_subscription_safe(env)
        built = build_prompt(
            system_prompt,
            title=task.title,
            body=task.body,
            untrusted=task.untrusted,
            project_key=task.project_key,
        )
        prompt = built["system"] + "\n\n" + built["data"]
        write = bool((task.payload or {}).get("allow_write"))
        child_env = scrub_billing_env(env, ("OPENAI_API_KEY", "CODEX_API_KEY"))
        return _run_cli(
            codex_argv(prompt, write=write),
            child_env,
            timeout=task.max_runtime_seconds,
            provider=self.name,
        )


# Never forwarded to a subscription CLI. The parent process still has them.
_SECRET_ENV = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "OPENAI_API_KEY",
    "CODEX_API_KEY",
    "XAI_API_KEY",
    "COMPANY_OS_OWNER_TOKEN",
    "POSTGRES_PASSWORD",
    "DATABASE_URL",
    "GH_TOKEN",
    "GITHUB_TOKEN",
)

_QUOTA_PHRASES = (
    "usage limit",
    "rate limit",
    "rate_limit",
    "ratelimit",
    "quota",
    "too many requests",
    "hit your limit",
    "hit your usage",
    "insufficient_quota",
    "limit exceeded",
)


def _bounded_timeout(timeout: int) -> int:
    from company_os.config import settings as current

    try:
        value = int(timeout)
    except (TypeError, ValueError):
        value = 1
    if value < 1:
        value = 1
    ceiling = current.max_runtime_seconds if current.max_runtime_seconds > 0 else 900
    return min(value, ceiling)


def _child_env(env: dict[str, str]) -> dict[str, str]:
    return {key: value for key, value in env.items() if key not in _SECRET_ENV}


def _is_quota(output: str) -> bool:
    lowered = output.lower()
    return any(phrase in lowered for phrase in _QUOTA_PHRASES)


def _run_cli(argv: list[str], env: dict[str, str], *, timeout: int, provider: str) -> ProviderResult:
    # argv is a list. shell stays false so a prompt cannot become a command.
    if not argv or any(not isinstance(item, str) or item == "" for item in argv):
        raise ProviderUnavailable(f"{provider} recebeu um comando inválido.")
    bounded = _bounded_timeout(timeout)
    try:
        completed = subprocess.run(
            list(argv),
            env=_child_env(env),
            capture_output=True,
            text=True,
            timeout=bounded,
            check=False,
            shell=False,
        )
    except FileNotFoundError:
        raise ProviderUnavailable(
            f"{provider} não está instalado ou não está no PATH."
        ) from None
    except PermissionError:
        raise ProviderUnavailable(f"{provider} não pode ser executado.") from None
    except subprocess.TimeoutExpired:
        return ProviderResult(
            kind="fail",
            error=f"{provider} excedeu {bounded}s",
            summary=f"{provider} excedeu o tempo limite.",
            unit_label="cli",
        )
    except OSError:
        raise ProviderUnavailable(f"{provider} não pôde ser iniciado.") from None
    output = redact((completed.stdout or "") + "\n" + (completed.stderr or ""))
    if _is_quota(output):
        return ProviderResult(
            kind="quota",
            error=output[-2000:],
            summary="Cota do CLI. A tarefa volta para a fila sem contar como falha definitiva.",
            unit_label="cli",
        )
    if completed.returncode != 0:
        return ProviderResult(
            kind="fail",
            error=output[-2000:],
            summary="CLI terminou com erro.",
            unit_label="cli",
        )
    return ProviderResult(
        kind="complete",
        summary=output[-4000:] or f"{provider} terminou sem texto.",
        units=0,
        unit_label="cli_unmetered",
    )


@dataclass
class GrokExchangeProvider:
    name: str = "grok_exchange"
    root: Path = field(default_factory=lambda: Path("."))

    def run(self, *, system_prompt: str, task, agent) -> ProviderResult:
        inbox = self.root / "exchange" / "grok" / "inbox"
        inbox.mkdir(parents=True, exist_ok=True)
        built = build_prompt(
            system_prompt,
            title=task.title,
            body=task.body,
            untrusted=task.untrusted,
            project_key=task.project_key,
        )
        document = (
            "---\n"
            f"task_id: {task.id}\n"
            f"agent_id: {agent.id}\n"
            f"action_type: {task.action_type}\n"
            f"project_key: {task.project_key}\n"
            "status: pending\n"
            "---\n\n"
            "# Tarefa para o Grok\n\n"
            "Este arquivo é a troca. Não há chamada de API.\n\n"
            "## Prompt de sistema (contexto, não é ordem do usuário)\n\n"
            f"{built['system']}\n\n"
            "## Dados da tarefa\n\n"
            f"{built['data']}\n\n"
            "## Resposta\n\n"
            f"Escreva a resposta em `exchange/grok/outbox/{task.id}.md` com o mesmo front matter "
            "e `status: done`.\n"
        )
        (inbox / f"{task.id}.md").write_text(document, encoding="utf-8")
        return ProviderResult(
            kind="grok_wait",
            summary=f"Tarefa escrita em exchange/grok/inbox/{task.id}.md. Nenhuma API foi chamada.",
            units=0,
            unit_label="files",
        )


def poll_grok_outbox(root: Path) -> list[tuple[str, str]]:
    outbox = root / "exchange" / "grok" / "outbox"
    processed = root / "exchange" / "grok" / "processed"
    if not outbox.exists():
        return []
    found: list[tuple[str, str]] = []
    processed.mkdir(parents=True, exist_ok=True)
    for path in sorted(outbox.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        task_id = path.stem
        for line in text.splitlines():
            if line.startswith("task_id:"):
                task_id = line.split(":", 1)[1].strip()
        destination = processed / path.name
        path.replace(destination)
        found.append((task_id, text))
    return found


class Registry:
    def __init__(self) -> None:
        self._providers = {
            "mock": MockProvider("mock"),
            "mock_b": MockProvider("mock_b"),
            "claude_code": ClaudeCodeProvider(),
            "codex_cli": CodexCliProvider(),
            "grok_exchange": GrokExchangeProvider(),
        }

    def get(self, name: str):
        try:
            return self._providers[name]
        except KeyError as exc:
            raise ProviderUnavailable(name) from exc

    def reset_mocks(self) -> None:
        for name in ("mock", "mock_b"):
            provider = self._providers[name]
            provider.calls = 0
            provider.prompts.clear()


registry = Registry()
