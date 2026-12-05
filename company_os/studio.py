"""Squads, experiments, investment committee, and reinvestment proposals."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from company_os.engine import EngineError, create_task
from company_os.models import DecisionRecord, Experiment, Opportunity, new_id, utcnow
from company_os.revenue import (
    assert_can_open_experiment,
    kill_signals,
    reinvestment_gate,
)


def create_experiment(
    session: Session,
    *,
    title: str,
    stage: str = "discovery",
    squad_id: str | None = None,
    opportunity_id: str | None = None,
    is_template: bool = False,
    kill_notes: str = "",
) -> Experiment:
    if not is_template:
        assert_can_open_experiment(session)
    experiment = Experiment(
        id=new_id(),
        title=title,
        stage=stage,
        status="active",
        squad_id=squad_id,
        opportunity_id=opportunity_id,
        is_template=is_template,
        kill_notes=kill_notes,
    )
    session.add(experiment)
    session.flush()
    return experiment


def recommend_kills(session: Session) -> list[dict]:
    """Record recommendations. Does not close experiments and does not spend."""
    found = []
    rows = session.scalars(select(Experiment).where(Experiment.status == "active")).all()
    for experiment in rows:
        reasons = kill_signals(session, experiment)
        if not reasons:
            continue
        experiment.status = "kill_recommended"
        experiment.updated_at = utcnow()
        session.add(
            DecisionRecord(
                topic=experiment.title,
                outcome="kill_recommended",
                reason="; ".join(reasons),
                actor="system",
            )
        )
        found.append({"id": experiment.id, "reasons": reasons})
    session.flush()
    return found


def propose_reinvestment(session: Session, *, month: str, amount_brl: str, memo: str, actor: str):
    gate = reinvestment_gate(session, month)
    if not gate["may_open_proposal"]:
        session.add(
            DecisionRecord(
                topic=f"Reinvestimento {month}",
                outcome="refused_by_rule",
                reason=(
                    f"Lucro recebido no mês: R$ {gate['received_profit_brl']}. "
                    f"Mínimo para abrir proposta: R$ {gate['threshold_brl']}. "
                    "Pendências e projeções não entram. Nada foi executado."
                ),
                actor=actor,
            )
        )
        return None
    task = create_task(
        session,
        title=f"Proposta de reinvestimento {month}",
        body=(
            f"Valor proposto: R$ {amount_brl}. {memo}\n"
            "Isto é uma proposta. Não há transferência, compra nem contratação."
        ),
        action_type="reinvestment",
        assignee_id="cfo",
        created_by=actor,
        business_unit="finance",
        project_key="reinvestment",
    )
    return task


def convene_investment_committee(session: Session, opportunity_id: str, *, actor: str) -> list[str]:
    opportunity = session.get(Opportunity, opportunity_id)
    if opportunity is None:
        raise EngineError("oportunidade inexistente")
    if opportunity.is_example:
        raise EngineError("o placeholder de exemplo não entra em comitê")
    brief = (
        f"Oportunidade: {opportunity.title}\n"
        f"Horizonte: {opportunity.horizon}\n"
        f"Notas: {opportunity.notes}\n"
        "Não invente demanda, preço ou receita. Separe fato, hipótese e desconhecido."
    )
    seats = [
        ("market_researcher", "research", "Defender ou recusar a demanda com evidência pública"),
        ("cto", "planning", "Dizer se dá para construir com o que o presidente já tem"),
        ("sales", "planning", "Desenhar o caminho até a primeira venda, sem enviar mensagem"),
        ("financial_analyst", "planning", "Estimar margem sem contar lead ou proposta como receita"),
        ("audit_director", "research", "Argumentar contra: risco, custo oculto e motivo para matar"),
    ]
    parent = create_task(
        session,
        title=f"Consolidar comitê: {opportunity.title}",
        body="Esperar os cinco pareceres. Discordar se algum parecer inventar número.",
        action_type="planning",
        assignee_id="ceo",
        created_by=actor,
        business_unit=opportunity.business_unit,
        project_key=f"opportunity-{opportunity.id[:8]}",
        priority=50,
    )
    parent.status = "waiting_dependency"
    ids = [parent.id]
    for agent_id, action, title in seats:
        child = create_task(
            session,
            title=title,
            body=brief,
            action_type=action,
            assignee_id=agent_id,
            created_by=actor,
            business_unit=opportunity.business_unit,
            project_key=parent.project_key,
            parent_id=parent.id,
            origin_key=parent.origin_key,
            depth=parent.depth + 1,
            priority=10,
        )
        ids.append(child.id)
    return ids
