from datetime import timedelta
from decimal import Decimal

import pytest

from company_os.engine import tick
from company_os.models import Approval, Experiment, FinanceEntry, Opportunity, utcnow
from company_os.policy import CRITERIA
from company_os.providers import registry
from company_os.revenue import (
    PolicyError,
    active_experiment_count,
    finance_buckets,
    milestones,
    score_opportunity,
)
from company_os.studio import (
    convene_investment_committee,
    create_experiment,
    propose_reinvestment,
    recommend_kills,
)


def _entry(db, *, kind, direction, amount, day="2026-12-05"):
    db.add(
        FinanceEntry(
            kind=kind,
            direction=direction,
            amount_brl=amount,
            occurred_on=day,
            memo="teste",
            created_by="owner",
        )
    )


def test_buckets_never_add_pending_or_projection(db):
    _entry(db, kind="received", direction="in", amount="100.00")
    _entry(db, kind="pending", direction="in", amount="500.00")
    _entry(db, kind="projection", direction="in", amount="900.00")
    db.commit()
    buckets = finance_buckets(db)
    assert buckets["received"] == Decimal("100.00")
    assert buckets["pending"] == Decimal("500.00")
    assert buckets["projection"] == Decimal("900.00")
    reached = {item["id"]: item["reached"] for item in milestones(db, today=__import__("datetime").date(2026, 12, 5))}
    assert reached["first_sale"] is True
    assert reached["brl_100"] is True
    assert reached["brl_500"] is False
    assert reached["brl_3000_month"] is False


def test_score_uses_twelve_criteria(db):
    scores = {name: 5 for name in CRITERIA}
    assert score_opportunity(scores) == Decimal("5")
    assert len(CRITERIA) == 12
    scores["willingness_to_pay"] = 11
    with pytest.raises(PolicyError):
        score_opportunity(scores)


def test_reinvestment_is_never_automatic(db):
    _entry(db, kind="received", direction="in", amount="1999.00")
    _entry(db, kind="projection", direction="in", amount="99999.00")
    db.commit()
    refused = propose_reinvestment(db, month="2026-12", amount_brl="100", memo="cedo demais", actor="owner")
    assert refused is None
    _entry(db, kind="received", direction="in", amount="501.00")
    _entry(db, kind="received", direction="out", amount="400.00")
    db.commit()
    # 1999 + 501 - 400 = 2100 received profit
    task = propose_reinvestment(db, month="2026-12", amount_brl="100", memo="ainda precisa do presidente", actor="owner")
    db.commit()
    assert task.status == "waiting_approval"
    result = tick(db)
    assert result["provider_calls"] == 0
    assert registry.get("mock").calls == 0
    assert db.query(Approval).filter(Approval.action_type == "reinvestment").count() == 1


def test_experiment_cap_and_template(db):
    assert active_experiment_count(db) == 1
    create_experiment(db, title="modelo", is_template=True)
    assert active_experiment_count(db) == 1
    for index in range(4):
        create_experiment(db, title=f"experimento {index}")
    assert active_experiment_count(db) == 5
    with pytest.raises(PolicyError):
        create_experiment(db, title="sexto")


def test_kill_recommends_without_closing_or_spending(db):
    opportunity = Opportunity(
        title="Hipótese fraca",
        stage="validation",
        horizon=1,
        scores={name: 1 for name in CRITERIA},
        is_example=False,
        notes="notas de teste, não de mercado",
    )
    db.add(opportunity)
    db.flush()
    experiment = db.query(Experiment).filter(Experiment.is_template.is_(False)).one()
    experiment.opportunity_id = opportunity.id
    experiment.stage = "validation"
    experiment.updated_at = utcnow() - timedelta(days=31)
    db.commit()
    found = recommend_kills(db)
    db.refresh(experiment)
    assert found
    assert experiment.status == "kill_recommended"
    assert experiment.status != "closed"
    assert registry.get("mock").calls == 0


def test_committee_waits_for_five_opinions(db):
    opportunity = Opportunity(
        title="Ideia ainda não pesquisada",
        stage="investigation",
        horizon=1,
        scores={},
        is_example=False,
        notes="Sem número inventado.",
    )
    db.add(opportunity)
    db.flush()
    example = db.query(Opportunity).filter(Opportunity.is_example.is_(True)).one()
    with pytest.raises(Exception):
        convene_investment_committee(db, example.id, actor="owner")
    ids = convene_investment_committee(db, opportunity.id, actor="owner")
    db.commit()
    assert len(ids) == 6
    for _ in range(5):
        tick(db)
    from company_os.models import Task

    parent = db.get(Task, ids[0])
    assert parent.status == "queued"
    tick(db)
    db.refresh(parent)
    assert parent.status == "completed"
    assert registry.get("mock").calls == 6
