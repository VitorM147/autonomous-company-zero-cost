"""Visual office and owner inbox. Every figure on screen comes from Postgres."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

import yaml
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select

from company_os.auth import (
    OwnerAuthMiddleware,
    attach_session_cookie,
    clear_session_cookie,
    csrf_token,
    owner_request_ok,
    safe_next,
    token_matches,
)
from company_os.config import settings
from company_os.db import init_db, ping, session_scope
from company_os.engine import (
    EngineError,
    create_task,
    decide_approval,
    operations_suspended,
    set_operations,
    tick,
    update_agent_tools,
)
from company_os.models import Agent, Approval, Experiment, FinanceEntry, Opportunity, Run, Squad, Task, TaskEvent
from company_os.policy import ACTION_CLASS, CRITERIA_LABELS_PT
from company_os.providers import provider_status
from company_os.revenue import finance_buckets, milestones
from company_os.seed import seed_if_empty
from company_os.worker import Worker

ROOT = Path(__file__).resolve().parents[1]
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
templates.env.globals["csrf_value"] = csrf_token
templates.env.globals["provider_status"] = provider_status


def _company() -> dict:
    path = ROOT / "config" / "company.yaml"
    if not path.exists():
        return {"name": "Estúdio Autônomo", "president": "Vitor Moreira Dos Santos"}
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with session_scope() as session:
        seed_if_empty(session)
    worker = None
    if settings.worker_enabled:
        worker = Worker()
        worker.start()
        app.state.worker = worker
    try:
        yield
    finally:
        if worker is not None:
            worker.stop()


app = FastAPI(title="Estúdio Autônomo", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")
app.add_middleware(OwnerAuthMiddleware)


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"error": exc.detail}, status_code=exc.status_code)
    return templates.TemplateResponse(
        request,
        "error.html",
        {"status": exc.status_code, "detail": exc.detail, "company": _company()},
        status_code=exc.status_code,
    )


def _office(session):
    cards = []
    agents = session.scalars(select(Agent).order_by(Agent.display_name)).all()
    for agent in agents:
        current = session.scalar(
            select(Task)
            .where(
                Task.assignee_id == agent.id,
                Task.status.in_(("running", "queued", "waiting_approval", "waiting_grok", "blocked", "needs_revision")),
            )
            .order_by(Task.updated_at.desc())
        )
        last_run = session.scalar(select(Run).where(Run.agent_id == agent.id).order_by(Run.id.desc()))
        cards.append({"agent": agent, "current": current, "last_run": last_run})
    return cards


def _base(session) -> dict:
    return {
        "company": _company(),
        "provider_mode": settings.provider_mode,
        "suspended": operations_suspended(session),
        "concurrency": settings.max_concurrency,
    }


@app.get("/health")
def health():
    ping()
    return {
        "ok": True,
        "database": "up",
        "worker_enabled": settings.worker_enabled,
        **provider_status(),
    }


@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request, next: str = "/"):
    if token_matches(request.cookies.get("company_os_session")):
        return RedirectResponse(safe_next(next), status_code=303)
    return templates.TemplateResponse(
        request,
        "login.html",
        {"company": _company(), "next": safe_next(next), "error": ""},
    )


@app.post("/login", response_class=HTMLResponse)
def login_submit(request: Request, token: str = Form(""), next: str = Form("/")):
    destination = safe_next(next)
    if not token_matches(token):
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "company": _company(),
                "next": destination,
                "error": "Token do presidente inválido.",
            },
            status_code=401,
        )
    response = RedirectResponse(destination, status_code=303)
    attach_session_cookie(response)
    return response


@app.post("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    clear_session_cookie(response)
    return response


@app.get("/", response_class=HTMLResponse)
def office(request: Request):
    with session_scope() as session:
        return templates.TemplateResponse(
            request,
            "office.html",
            {**_base(session), "cards": _office(session), "squads": session.scalars(select(Squad)).all()},
        )


@app.get("/approvals", response_class=HTMLResponse)
def approvals(request: Request):
    with session_scope() as session:
        rows = session.scalars(select(Approval).order_by(Approval.created_at.desc())).all()
        return templates.TemplateResponse(request, "approvals.html", {**_base(session), "approvals": rows})


@app.get("/tasks", response_class=HTMLResponse)
def tasks(request: Request):
    with session_scope() as session:
        rows = session.scalars(select(Task).order_by(Task.created_at.desc())).all()
        agents = session.scalars(select(Agent).order_by(Agent.display_name)).all()
        return templates.TemplateResponse(
            request,
            "tasks.html",
            {**_base(session), "tasks": rows, "agents": agents, "actions": sorted(ACTION_CLASS)},
        )


@app.get("/pipeline", response_class=HTMLResponse)
def pipeline(request: Request):
    with session_scope() as session:
        return templates.TemplateResponse(
            request,
            "pipeline.html",
            {
                **_base(session),
                "opportunities": session.scalars(select(Opportunity).order_by(Opportunity.created_at)).all(),
                "experiments": session.scalars(select(Experiment).order_by(Experiment.created_at)).all(),
                "criteria": CRITERIA_LABELS_PT,
            },
        )


@app.get("/audit", response_class=HTMLResponse)
def audit(request: Request):
    with session_scope() as session:
        events = session.scalars(select(TaskEvent).order_by(TaskEvent.id.desc()).limit(200)).all()
        return templates.TemplateResponse(request, "audit.html", {**_base(session), "events": events})


@app.get("/usage", response_class=HTMLResponse)
def usage(request: Request):
    with session_scope() as session:
        runs = session.scalars(select(Run).order_by(Run.id.desc()).limit(100)).all()
        buckets = finance_buckets(session)
        return templates.TemplateResponse(
            request,
            "usage.html",
            {
                **_base(session),
                "runs": runs,
                "buckets": {key: f"{value:.2f}" for key, value in buckets.items()},
                "milestones": milestones(session),
                "entries": session.scalars(select(FinanceEntry).order_by(FinanceEntry.id.desc())).all(),
            },
        )


@app.get("/api/office")
def api_office():
    with session_scope() as session:
        payload = []
        for card in _office(session):
            agent = card["agent"]
            current = card["current"]
            last_run = card["last_run"]
            payload.append(
                {
                    "id": agent.id,
                    "name": agent.display_name,
                    "role": agent.role_title,
                    "status": agent.status,
                    "current_task": None
                    if current is None
                    else {"id": current.id, "title": current.title, "status": current.status},
                    "last_run": None
                    if last_run is None
                    else {
                        "provider": last_run.provider,
                        "status": last_run.status,
                        "unit_label": last_run.unit_label,
                        "units": last_run.units,
                        "finished_at": last_run.finished_at.isoformat() if last_run.finished_at else None,
                    },
                }
            )
        return {"provider_mode": settings.provider_mode, "agents": payload}


@app.post("/tasks")
def post_task(
    title: str = Form(...),
    body: str = Form(""),
    action_type: str = Form(...),
    assignee_id: str = Form(...),
    project_key: str = Form("default"),
    channel: str = Form(""),
    untrusted: str = Form(""),
):
    try:
        with session_scope() as session:
            task = create_task(
                session,
                title=title,
                body=body,
                action_type=action_type,
                assignee_id=assignee_id,
                created_by="owner",
                project_key=project_key or "default",
                channel=channel or None,
                untrusted=untrusted == "on",
            )
            task_id = task.id
            status = task.status
    except (EngineError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RedirectResponse(f"/tasks?created={task_id}&status={status}", status_code=303)


@app.post("/tick")
def post_tick():
    with session_scope() as session:
        result = tick(session)
    return RedirectResponse(f"/audit?tick={result.get('reason', 'ok')}", status_code=303)


@app.post("/approvals/{approval_id}")
def post_approval(
    approval_id: str,
    decision: str = Form(...),
    note: str = Form(""),
):
    try:
        with session_scope() as session:
            decide_approval(session, approval_id, decision=decision, actor="owner", note=note)
    except EngineError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RedirectResponse("/approvals", status_code=303)


@app.post("/operations")
def post_operations(value: str = Form(...)):
    if value not in {"suspended", "running"}:
        raise HTTPException(status_code=400, detail="estado inválido")
    with session_scope() as session:
        set_operations(session, value, "owner")
    return RedirectResponse("/", status_code=303)


@app.post("/api/governance/financial-rules")
def financial_rules_rejected():
    raise HTTPException(
        status_code=403,
        detail=(
            "Regras financeiras não são editáveis em tempo de execução, nem pelo presidente. "
            "A mudança entra por commit revisado em company_os/policy.py."
        ),
    )


class ToolUpdate(BaseModel):
    actor: str
    token: str = ""
    tools: list[str] = Field(default_factory=list)


@app.post("/api/agents/{agent_id}/tools")
def post_tools(agent_id: str, request_body: ToolUpdate, request: Request):
    if request_body.actor.startswith("owner"):
        if not owner_request_ok(request, request_body.token):
            raise HTTPException(status_code=401, detail="Token do presidente inválido.")
    try:
        with session_scope() as session:
            update_agent_tools(session, agent_id, request_body.tools, actor=request_body.actor)
    except EngineError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return {"ok": True, "agent_id": agent_id}
