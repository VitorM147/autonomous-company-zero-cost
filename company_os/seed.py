"""Load versioned agent, squad, and experiment files into an empty database."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from company_os.injection import sha256_text
from company_os.models import Agent, Experiment, Opportunity, PluginRecord, Squad
from company_os.plugins import validate_manifest

ROOT = Path(__file__).resolve().parents[1]


def seed_if_empty(session: Session) -> None:
    existing = session.scalar(select(Agent).limit(1))
    if existing is not None:
        return
    seed(session)


def seed(session: Session) -> None:
    _seed_agents(session)
    _seed_squads(session)
    _seed_experiment(session)
    _seed_plugins(session)


def _seed_agents(session: Session) -> None:
    paths = sorted((ROOT / "agents").glob("*/agent.yaml"))
    docs = []
    for path in paths:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        prompt = (path.parent / "prompt.md").read_text(encoding="utf-8")
        data["prompt_path"] = str(path.parent / "prompt.md")
        data["prompt_sha256"] = sha256_text(prompt)
        docs.append(data)
    # Insert without superiors first so foreign keys resolve, then set them.
    superiors = {}
    for data in docs:
        superiors[data["id"]] = data.get("superior_id")
        session.add(_agent(data, superior=None))
    session.flush()
    for agent_id, superior_id in superiors.items():
        if superior_id:
            session.get(Agent, agent_id).superior_id = superior_id


def _agent(data: dict, superior: str | None) -> Agent:
    return Agent(
        id=data["id"],
        display_name=data["display_name"],
        role_title=data["role_title"],
        superior_id=superior,
        mission=data["mission"],
        responsibilities=data["responsibilities"],
        prompt_path=data["prompt_path"],
        prompt_sha256=data["prompt_sha256"],
        intended_provider=data["intended_provider"],
        tools=list(data["tools"]),
        allowed_actions=list(data["allowed_actions"]),
        autonomy_level=int(data["autonomy_level"]),
        kpis=data["kpis"],
        done_criteria=data["done_criteria"],
        limits=data["limits"],
        escalation=data["escalation"],
        status="active",
    )


def _seed_squads(session: Session) -> None:
    for path in sorted((ROOT / "squads").glob("*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        session.add(
            Squad(
                id=data["id"],
                name=data["name"],
                leader_id=data["leader_id"],
                economic_goal=data["economic_goal"],
                scope=data["scope"],
                agent_ids=list(data["agent_ids"]),
                tools=list(data["tools"]),
                kpis=data["kpis"],
                compute_budget=data["compute_budget"],
                review_date=data["review_date"],
                closure_criteria=data["closure_criteria"],
            )
        )


def _seed_experiment(session: Session) -> None:
    path = ROOT / "experiments" / "comercial-01.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    opportunity = Opportunity(
        title=data["opportunity_title"],
        stage=data["stage"],
        horizon=int(data.get("horizon", 1)),
        scores={},
        is_example=True,
        notes=data["notes"],
        business_unit=data.get("business_unit", "studio"),
    )
    session.add(opportunity)
    session.flush()
    session.add(
        Experiment(
            title=data["title"],
            opportunity_id=opportunity.id,
            squad_id=data["squad_id"],
            stage=data["stage"],
            status="active",
            is_template=False,
            kill_notes=data["kill_notes"],
        )
    )


def _seed_plugins(session: Session) -> None:
    for path in sorted((ROOT / "plugins").glob("*.json")):
        manifest = json.loads(path.read_text(encoding="utf-8"))
        validate_manifest(manifest)
        session.add(
            PluginRecord(
                id=manifest["identity"],
                version=manifest["version"],
                manifest=manifest,
                installed=False,
            )
        )
