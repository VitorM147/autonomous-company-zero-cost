"""Event-driven task engine.

A tick with an empty queue does not call a provider. Quota exhaustion pauses
the provider and leaves the task queued. Red actions do not run until the
president approves the current content hash.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from company_os.config import settings
from company_os.injection import content_hash, injection_flags, redact
from company_os.models import (
    Agent,
    Approval,
    ChannelAuthorization,
    ControlFlag,
    DecisionRecord,
    HumanCorrection,
    ProviderState,
    Run,
    SkillProposal,
    Task,
    TaskEvent,
    new_id,
    utcnow,
)
from company_os.policy import approval_class
from company_os.providers import BillingGuard, ProviderUnavailable, registry


class EngineError(ValueError):
    pass


def _event(session: Session, kind: str, actor: str, detail: dict | None = None, task_id: str | None = None) -> None:
    session.add(
        TaskEvent(
            task_id=task_id,
            kind=kind,
            actor=actor,
            detail=redact_detail(detail or {}),
        )
    )


def redact_detail(detail: dict) -> dict:
    cleaned = {}
    for key, value in detail.items():
        cleaned[key] = redact(value) if isinstance(value, str) else value
    return cleaned


def _provider_state(session: Session, name: str) -> ProviderState:
    state = session.get(ProviderState, name)
    if state is None:
        state = ProviderState(name=name, hourly_limit=settings.provider_hourly_limit)
        session.add(state)
        session.flush()
    return state


def operations_suspended(session: Session) -> bool:
    flag = session.get(ControlFlag, "operations")
    return flag is not None and flag.value == "suspended"


def set_operations(session: Session, value: str, actor: str) -> None:
    flag = session.get(ControlFlag, "operations")
    if flag is None:
        flag = ControlFlag(key="operations", value=value)
        session.add(flag)
    else:
        flag.value = value
    _event(session, "operations_" + value, actor, {})


def resolve_provider_name(agent: Agent, override: str | None) -> str:
    from company_os.config import settings as current

    if override:
        return override
    if current.provider_mode == "mock" and agent.intended_provider != "grok_exchange":
        return "mock"
    return agent.intended_provider


def create_task(
    session: Session,
    *,
    title: str,
    body: str = "",
    action_type: str,
    assignee_id: str,
    created_by: str,
    project_key: str = "default",
    business_unit: str = "studio",
    channel: str | None = None,
    parent_id: str | None = None,
    origin_key: str | None = None,
    depth: int = 0,
    payload: dict | None = None,
    provider: str | None = None,
    untrusted: bool = False,
    priority: int = 100,
    deadline_at: datetime | None = None,
    max_attempts: int | None = None,
) -> Task:
    agent = session.get(Agent, assignee_id)
    if agent is None:
        raise EngineError(f"agente inexistente: {assignee_id}")
    if agent.status != "active":
        raise EngineError(f"agente suspenso: {assignee_id}")
    klass = approval_class(action_type)
    if action_type not in set(agent.allowed_actions) and klass != "red":
        raise EngineError(f"{assignee_id} não pode executar {action_type}")
    flags = injection_flags(body) if untrusted else []
    task = Task(
        id=new_id(),
        title=title.strip(),
        body=body,
        status="queued",
        action_type=action_type,
        approval_class=klass,
        channel=channel,
        assignee_id=assignee_id,
        created_by=created_by,
        business_unit=business_unit,
        project_key=project_key,
        parent_id=parent_id,
        origin_key=origin_key or new_id(),
        depth=depth,
        payload=payload or {},
        provider=provider,
        untrusted=untrusted,
        priority=priority,
        deadline_at=deadline_at,
        content_hash=content_hash(title.strip(), body, action_type),
        max_attempts=max_attempts or settings.max_attempts,
        max_runtime_seconds=settings.max_runtime_seconds,
    )
    if klass == "red" or (klass == "yellow" and not _channel_open(session, channel, action_type)):
        task.status = "waiting_approval"
    session.add(task)
    session.flush()
    _event(session, "created", created_by, {"action_type": action_type, "class": klass}, task.id)
    if flags:
        _event(session, "injection_flagged", "system", {"flags": flags}, task.id)
    if task.status == "waiting_approval":
        _open_approval(session, task)
    return task


def _channel_open(session: Session, channel: str | None, action_type: str) -> bool:
    if not channel:
        return False
    row = session.scalar(
        select(ChannelAuthorization).where(
            ChannelAuthorization.channel == channel,
            ChannelAuthorization.action_type == action_type,
            ChannelAuthorization.active.is_(True),
        )
    )
    return row is not None


def _open_approval(session: Session, task: Task) -> Approval:
    existing = session.scalar(
        select(Approval).where(Approval.task_id == task.id, Approval.status == "pending")
    )
    if existing:
        existing.materials = {
            "title": task.title,
            "body": task.body,
            "content_hash": task.content_hash,
            "project_key": task.project_key,
        }
        return existing
    approval = Approval(
        task_id=task.id,
        approval_class=task.approval_class,
        action_type=task.action_type,
        channel=task.channel,
        business_unit=task.business_unit,
        agent_id=task.assignee_id,
        materials={
            "title": task.title,
            "body": task.body,
            "content_hash": task.content_hash,
            "project_key": task.project_key,
        },
    )
    session.add(approval)
    session.flush()
    _event(session, "approval_required", "system", {"approval_id": approval.id}, task.id)
    return approval


def revise_task(session: Session, task_id: str, *, title: str | None, body: str | None, actor: str) -> Task:
    task = session.get(Task, task_id)
    if task is None:
        raise EngineError("tarefa inexistente")
    if title is not None:
        task.title = title
    if body is not None:
        task.body = body
    task.content_hash = content_hash(task.title, task.body, task.action_type)
    task.updated_at = utcnow()
    if task.approved_hash and task.approved_hash != task.content_hash:
        task.status = "waiting_approval"
        task.approved_hash = None
        _open_approval(session, task)
        _event(session, "reapproval_required", actor, {"content_hash": task.content_hash}, task.id)
    return task


def decide_approval(
    session: Session,
    approval_id: str,
    *,
    decision: str,
    actor: str,
    note: str = "",
) -> Approval:
    if not actor.startswith("owner"):
        raise EngineError("só o presidente decide aprovações")
    approval = session.get(Approval, approval_id)
    if approval is None:
        raise EngineError("aprovação inexistente")
    if approval.status != "pending":
        raise EngineError("aprovação já decidida")
    allowed = {
        "approve",
        "reject",
        "request_revision",
        "suspend",
        "authorize_publish",
        "authorize_launch",
        "authorize_investment",
    }
    if decision not in allowed:
        raise EngineError("decisão inválida")
    task = session.get(Task, approval.task_id)
    if task is None:
        raise EngineError("tarefa da aprovação desapareceu")
    if decision in {"authorize_publish", "authorize_launch", "authorize_investment"}:
        expected = {
            "authorize_publish": {"publishing"},
            "authorize_launch": {"deploy", "irreversible_change"},
            "authorize_investment": {"reinvestment", "spending"},
        }[decision]
        if task.action_type not in expected:
            raise EngineError("essa autorização não corresponde à ação")
    approval.status = decision
    approval.decision_note = note
    approval.decided_by = actor
    approval.decided_at = utcnow()
    if decision in {"approve", "authorize_publish", "authorize_launch", "authorize_investment"}:
        if task.content_hash != approval.materials.get("content_hash"):
            raise EngineError("o material mudou; é preciso nova aprovação")
        task.approved_hash = task.content_hash
        task.status = "queued"
        if task.approval_class == "yellow" and task.channel:
            _grant_channel(session, task, actor)
    elif decision == "reject":
        task.status = "rejected"
    elif decision == "request_revision":
        task.status = "needs_revision"
    elif decision == "suspend":
        task.status = "suspended"
        set_operations(session, "suspended", actor)
    task.updated_at = utcnow()
    _event(session, "approval_decided", actor, {"decision": decision, "note": note}, task.id)
    return approval


def _grant_channel(session: Session, task: Task, actor: str) -> None:
    if not task.channel:
        return
    existing = session.scalar(
        select(ChannelAuthorization).where(ChannelAuthorization.channel == task.channel)
    )
    if existing:
        existing.active = True
        existing.action_type = task.action_type
        existing.granted_by = actor
        return
    session.add(
        ChannelAuthorization(
            channel=task.channel,
            action_type=task.action_type,
            granted_by=actor,
            active=True,
        )
    )


def record_correction(session: Session, *, note: str, actor: str, task_id: str | None = None) -> SkillProposal:
    session.add(HumanCorrection(task_id=task_id, note=note, actor=actor))
    proposal = SkillProposal(
        title=f"Correção: {note[:80]}",
        body=note,
        source="human_correction",
        status="pending",
    )
    session.add(proposal)
    session.flush()
    _event(session, "skill_proposed", actor, {"proposal_id": proposal.id}, task_id)
    return proposal


def decide_skill(session: Session, proposal_id: str, *, accept: bool, actor: str, root: Path) -> SkillProposal:
    if not actor.startswith("owner"):
        raise EngineError("só o presidente aprova skills")
    proposal = session.get(SkillProposal, proposal_id)
    if proposal is None:
        raise EngineError("proposta inexistente")
    proposal.status = "approved" if accept else "rejected"
    proposal.decided_at = utcnow()
    session.flush()
    if accept:
        folder = root / "knowledge" / "skills" / "approved"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{proposal.id}.md"
        path.write_text(
            f"# {proposal.title}\n\nVersão: {proposal.version}\nStatus: aprovada\n\n{proposal.body}\n",
            encoding="utf-8",
        )
        session.add(
            DecisionRecord(
                topic=proposal.title,
                outcome="skill_approved",
                reason="Skill versionada em knowledge/. Permissões e regras financeiras não foram alteradas.",
                actor=actor,
            )
        )
    return proposal


def update_agent_tools(session: Session, agent_id: str, tools: list[str], *, actor: str) -> Agent:
    if actor.startswith("agent:"):
        raise EngineError("agentes não alteram as próprias permissões")
    if not actor.startswith("owner"):
        raise EngineError("ator não autorizado")
    agent = session.get(Agent, agent_id)
    if agent is None:
        raise EngineError("agente inexistente")
    before = list(agent.tools)
    agent.tools = list(tools)
    _event(session, "permissions_changed", actor, {"agent": agent_id, "before": before, "after": tools})
    return agent


def tick(session: Session, *, now: datetime | None = None, exchange_root: Path | None = None) -> dict:
    try:
        return _tick(session, now=now, exchange_root=exchange_root)
    finally:
        session.flush()


def _tick(session: Session, *, now: datetime | None = None, exchange_root: Path | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    root = exchange_root or Path(settings.exchange_root)
    recovered = _recover_stale(session, now)
    grok_done = _ingest_grok(session, root)
    _emit_deadlines(session, now)
    if operations_suspended(session):
        return {"processed": 0, "provider_calls": 0, "reason": "suspended", "recovered": recovered}

    task = _claim(session, now)
    if task is None:
        return {
            "processed": 0,
            "provider_calls": 0,
            "reason": "idle",
            "recovered": recovered,
            "grok_ingested": grok_done,
        }

    if _needs_gate(session, task):
        task.status = "waiting_approval"
        task.updated_at = now
        _open_approval(session, task)
        return {"processed": 1, "provider_calls": 0, "reason": "approval", "task_id": task.id}

    if task.action_type == "deterministic_report":
        _complete_deterministic(session, task, now)
        return {"processed": 1, "provider_calls": 0, "reason": "deterministic", "task_id": task.id}

    agent = session.get(Agent, task.assignee_id)
    provider_name = resolve_provider_name(agent, task.provider)
    if not _provider_available(session, provider_name, now):
        fallback = (task.payload or {}).get("fallback_provider") if (task.payload or {}).get("allow_fallback") else None
        if fallback and _provider_available(session, fallback, now):
            provider_name = fallback
            _event(session, "fallback", "system", {"provider": fallback}, task.id)
        else:
            state = _provider_state(session, provider_name)
            task.status = "queued"
            task.not_before = state.paused_until or (now + timedelta(seconds=30))
            task.updated_at = now
            _event(session, "quota_paused", "system", {"provider": provider_name}, task.id)
            return {"processed": 0, "provider_calls": 0, "reason": "provider_paused", "task_id": task.id}

    if not _take_rate_slot(session, provider_name, now):
        task.status = "queued"
        task.not_before = now + timedelta(minutes=5)
        task.updated_at = now
        _event(session, "rate_limited", "system", {"provider": provider_name}, task.id)
        return {"processed": 0, "provider_calls": 0, "reason": "rate_limited", "task_id": task.id}

    if provider_name == "grok_exchange":
        registry.get("grok_exchange").root = root
        result = registry.get("grok_exchange").run(
            system_prompt=_system_prompt(agent), task=task, agent=agent
        )
        task.status = "waiting_grok"
        task.summary = result.summary
        task.updated_at = now
        session.add(
            Run(
                task_id=task.id,
                agent_id=agent.id,
                provider=provider_name,
                status="waiting_grok",
                started_at=now,
                finished_at=now,
                unit_label="files",
                units=0,
                summary=result.summary,
            )
        )
        _event(session, "grok_inbox", "system", {"summary": result.summary}, task.id)
        return {"processed": 1, "provider_calls": 0, "reason": "grok_wait", "task_id": task.id}

    task.status = "running"
    task.updated_at = now
    session.flush()
    provider = registry.get(provider_name)
    try:
        result = provider.run(system_prompt=_system_prompt(agent), task=task, agent=agent)
    except BillingGuard as exc:
        task.status = "blocked"
        task.summary = str(exc)
        task.updated_at = now
        _event(session, "billing_guard", "system", {"error": str(exc)}, task.id)
        return {"processed": 1, "provider_calls": 0, "reason": "billing_guard", "task_id": task.id}
    except ProviderUnavailable as exc:
        task.status = "queued"
        task.not_before = now + timedelta(minutes=10)
        task.updated_at = now
        _event(session, "provider_missing", "system", {"error": str(exc)}, task.id)
        return {"processed": 0, "provider_calls": 0, "reason": "provider_missing", "task_id": task.id}

    _apply_result(session, task, agent, provider_name, result, now)
    return {
        "processed": 1,
        "provider_calls": 1,
        "reason": result.kind,
        "task_id": task.id,
        "recovered": recovered,
    }


def _system_prompt(agent: Agent) -> str:
    path = Path(agent.prompt_path)
    if path.exists():
        return path.read_text(encoding="utf-8")
    return agent.mission


def _claim(session: Session, now: datetime) -> Task | None:
    return session.scalar(
        select(Task)
        .where(Task.status == "queued")
        .where(or_(Task.not_before.is_(None), Task.not_before <= now))
        .order_by(Task.priority.asc(), Task.created_at.asc())
        .with_for_update(skip_locked=True)
        .limit(1)
    )


def _needs_gate(session: Session, task: Task) -> bool:
    if task.approved_hash and task.approved_hash == task.content_hash:
        return False
    if task.approval_class == "green":
        return False
    if task.approval_class == "red":
        return True
    if task.approval_class == "yellow":
        return not _channel_open(session, task.channel, task.action_type)
    return True


def _provider_available(session: Session, name: str, now: datetime) -> bool:
    state = _provider_state(session, name)
    return state.paused_until is None or state.paused_until <= now


def _take_rate_slot(session: Session, name: str, now: datetime) -> bool:
    state = _provider_state(session, name)
    if state.window_started is None or now - state.window_started >= timedelta(hours=1):
        state.window_started = now
        state.runs_in_window = 0
    limit = state.hourly_limit or settings.provider_hourly_limit
    if state.runs_in_window >= limit:
        return False
    state.runs_in_window += 1
    return True


def _apply_result(session, task: Task, agent: Agent, provider_name: str, result, now: datetime) -> None:
    run = Run(
        task_id=task.id,
        agent_id=agent.id,
        provider=provider_name,
        status=result.kind,
        started_at=now,
        finished_at=now,
        unit_label=result.unit_label,
        units=result.units,
        error=result.error,
        summary=result.summary,
    )
    session.add(run)
    if result.kind == "complete":
        task.status = "completed"
        task.summary = result.summary
        _event(session, "completed", agent.id, {"summary": result.summary}, task.id)
        _release_parent(session, task)
    elif result.kind == "delegate":
        if task.depth + 1 >= settings.max_depth:
            task.status = "blocked"
            task.summary = "Profundidade máxima de delegação atingida."
            _event(session, "loop_blocked", "system", {"depth": task.depth}, task.id)
        else:
            child_payload = {}
            if result.child_script:
                child_payload["script"] = result.child_script
            try:
                create_task(
                    session,
                    title=result.child_title or task.title,
                    body=result.child_body or "",
                    action_type=_delegated_action(session, result.delegate_to, task.action_type),
                    assignee_id=result.delegate_to,
                    created_by=agent.id,
                    project_key=task.project_key,
                    business_unit=task.business_unit,
                    parent_id=task.id,
                    origin_key=task.origin_key,
                    depth=task.depth + 1,
                    payload=child_payload,
                    untrusted=task.untrusted,
                )
            except EngineError as exc:
                task.status = "blocked"
                task.summary = str(exc)
                _event(session, "loop_blocked", "system", {"error": str(exc)}, task.id)
            else:
                task.status = "completed"
                task.summary = result.summary
                _event(session, "delegated", agent.id, {"to": result.delegate_to}, task.id)
    elif result.kind == "quota":
        state = _provider_state(session, provider_name)
        state.paused_until = now + timedelta(seconds=settings.quota_pause_seconds)
        state.pause_reason = result.error or "quota"
        # The rate slot was consumed; give it back so a pause is not also a penalty.
        state.runs_in_window = max(0, state.runs_in_window - 1)
        task.status = "queued"
        task.not_before = state.paused_until
        task.summary = result.summary
        _event(session, "quota_paused", "system", {"provider": provider_name, "until": state.paused_until.isoformat()}, task.id)
    else:
        task.attempt += 1
        task.summary = result.error or result.summary
        if task.attempt < task.max_attempts:
            task.status = "queued"
            task.not_before = None
            _event(session, "failed", agent.id, {"error": result.error, "attempt": task.attempt}, task.id)
            _event(session, "requeued", "system", {"attempt": task.attempt}, task.id)
        else:
            task.status = "blocked"
            _event(session, "failed", agent.id, {"error": result.error, "attempt": task.attempt}, task.id)
            _event(session, "escalated", "system", {"to": agent.superior_id or "owner"}, task.id)
    task.updated_at = now


def _delegated_action(session: Session, agent_id: str, current: str) -> str:
    agent = session.get(Agent, agent_id)
    if agent and current in set(agent.allowed_actions):
        return current
    if agent and "planning" in set(agent.allowed_actions):
        return "planning"
    if agent and agent.allowed_actions:
        return agent.allowed_actions[0]
    return current


def _release_parent(session: Session, task: Task) -> None:
    if not task.parent_id:
        return
    parent = session.get(Task, task.parent_id)
    if parent is None or parent.status != "waiting_dependency":
        return
    siblings = session.scalars(select(Task).where(Task.parent_id == parent.id)).all()
    if siblings and all(item.status == "completed" for item in siblings):
        parent.status = "queued"
        parent.not_before = None
        parent.updated_at = utcnow()
        _event(session, "dependency_resolved", "system", {}, parent.id)


def _complete_deterministic(session: Session, task: Task, now: datetime) -> None:
    open_tasks = session.scalars(select(Task).where(Task.status.notin_(["completed", "rejected"]))).all()
    summary = (
        f"Relatório determinístico. Tarefas ainda abertas: {len(open_tasks) - 1}. "
        "Nenhum modelo foi chamado."
    )
    task.status = "completed"
    task.summary = summary
    task.updated_at = now
    session.add(
        Run(
            task_id=task.id,
            agent_id=task.assignee_id,
            provider="deterministic",
            status="completed",
            started_at=now,
            finished_at=now,
            unit_label="none",
            units=0,
            summary=summary,
        )
    )
    _event(session, "completed", "system", {"summary": summary}, task.id)


def _recover_stale(session: Session, now: datetime) -> int:
    rows = session.scalars(select(Task).where(Task.status == "running")).all()
    recovered = 0
    for task in rows:
        limit = task.updated_at + timedelta(seconds=task.max_runtime_seconds)
        if limit >= now:
            continue
        task.attempt += 1
        task.summary = "Execução interrompida pelo limite de tempo."
        if task.attempt < task.max_attempts:
            task.status = "queued"
            _event(session, "recovered", "system", {"attempt": task.attempt}, task.id)
        else:
            task.status = "blocked"
            _event(session, "escalated", "system", {"reason": "max_runtime"}, task.id)
        task.updated_at = now
        recovered += 1
    return recovered


def _emit_deadlines(session: Session, now: datetime) -> None:
    rows = session.scalars(
        select(Task).where(Task.deadline_at.is_not(None), Task.deadline_emitted.is_(False))
    ).all()
    for task in rows:
        if task.deadline_at <= now and task.status not in {"completed", "rejected"}:
            task.deadline_emitted = True
            _event(session, "deadline", "system", {"deadline_at": task.deadline_at.isoformat()}, task.id)


def _ingest_grok(session: Session, root: Path) -> int:
    from company_os.providers import poll_grok_outbox

    done = 0
    for task_id, text in poll_grok_outbox(root):
        task = session.get(Task, task_id)
        if task is None or task.status != "waiting_grok":
            continue
        task.status = "completed"
        task.summary = text[-2000:]
        task.updated_at = utcnow()
        _event(session, "grok_outbox", "owner", {"bytes": len(text)}, task.id)
        done += 1
    return done


def resume_provider(session: Session, name: str, *, actor: str) -> None:
    if not actor.startswith("owner"):
        raise EngineError("só o presidente retoma um provedor")
    state = _provider_state(session, name)
    state.paused_until = None
    state.pause_reason = ""
    waiting = session.scalars(select(Task).where(Task.status == "queued")).all()
    for task in waiting:
        task.not_before = None
    _event(session, "provider_resumed", actor, {"provider": name})
