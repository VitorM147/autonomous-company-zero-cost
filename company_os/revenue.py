"""Revenue accounting.

Received money, pending money, and projections are never added together.
Leads and proposals are not revenue.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from company_os.models import Experiment, FinanceEntry, Opportunity, utcnow
from company_os.policy import (
    CRITERIA,
    KILL_LEGAL_AT_OR_BELOW,
    KILL_SCORE_BELOW,
    KILL_STALE_DAYS,
    KILL_WILLINGNESS_AT_OR_BELOW,
    MAX_CONCURRENT_EXPERIMENTS,
    REINVESTMENT_MIN_MONTHLY_PROFIT_BRL,
)


class PolicyError(ValueError):
    pass


def _decimal(value: str | int | Decimal) -> Decimal:
    return Decimal(str(value))


def score_opportunity(scores: dict) -> Decimal:
    missing = [name for name in CRITERIA if name not in scores]
    if missing:
        raise PolicyError(f"critérios ausentes: {', '.join(missing)}")
    values = []
    for name in CRITERIA:
        number = int(scores[name])
        if number < 0 or number > 10:
            raise PolicyError(f"{name} fora de 0–10")
        values.append(number)
    return Decimal(sum(values)) / Decimal(len(CRITERIA))


def finance_buckets(session: Session, *, month: str | None = None) -> dict[str, Decimal]:
    buckets = {"received": Decimal("0"), "pending": Decimal("0"), "projection": Decimal("0")}
    rows = session.scalars(select(FinanceEntry)).all()
    for row in rows:
        if month and not row.occurred_on.startswith(month):
            continue
        if row.kind not in buckets:
            continue
        amount = _decimal(row.amount_brl)
        if row.direction == "out":
            amount = -amount
        buckets[row.kind] += amount
    return buckets


def monthly_received_profit(session: Session, month: str) -> Decimal:
    """Only kind=received counts. Pending and projection are ignored."""
    total = Decimal("0")
    rows = session.scalars(select(FinanceEntry).where(FinanceEntry.kind == "received")).all()
    for row in rows:
        if not row.occurred_on.startswith(month):
            continue
        amount = _decimal(row.amount_brl)
        total += amount if row.direction == "in" else -amount
    return total


def cumulative_received(session: Session) -> Decimal:
    total = Decimal("0")
    rows = session.scalars(select(FinanceEntry).where(FinanceEntry.kind == "received")).all()
    for row in rows:
        if row.direction == "in":
            total += _decimal(row.amount_brl)
    return total


def milestones(session: Session, *, today: date | None = None) -> list[dict]:
    today = today or datetime.now(timezone.utc).date()
    month = today.strftime("%Y-%m")
    received = cumulative_received(session)
    month_in = Decimal("0")
    rows = session.scalars(select(FinanceEntry).where(FinanceEntry.kind == "received")).all()
    for row in rows:
        if row.direction == "in" and row.occurred_on.startswith(month):
            month_in += _decimal(row.amount_brl)
    checks = {
        "first_sale": received > 0,
        "brl_100": received >= 100,
        "brl_500": received >= 500,
        "brl_1000": received >= 1000,
        "brl_3000_month": month_in >= 3000,
        "brl_10000_month": month_in >= 10000,
    }
    from company_os.policy import MILESTONES

    return [
        {"id": key, "label": label, "reached": checks[key]}
        for key, label in MILESTONES
    ]


def reinvestment_gate(session: Session, month: str) -> dict:
    profit = monthly_received_profit(session, month)
    allowed = profit >= Decimal(REINVESTMENT_MIN_MONTHLY_PROFIT_BRL)
    return {
        "month": month,
        "received_profit_brl": str(profit),
        "threshold_brl": str(REINVESTMENT_MIN_MONTHLY_PROFIT_BRL),
        "may_open_proposal": allowed,
        "automatic": False,
    }


def active_experiment_count(session: Session) -> int:
    rows = session.scalars(select(Experiment)).all()
    return sum(
        1
        for row in rows
        if not row.is_template and row.status not in {"closed", "suspended"}
    )


def assert_can_open_experiment(session: Session) -> None:
    if active_experiment_count(session) >= MAX_CONCURRENT_EXPERIMENTS:
        raise PolicyError(
            f"limite de {MAX_CONCURRENT_EXPERIMENTS} experimentos concorrentes atingido"
        )


def kill_signals(session: Session, experiment: Experiment, *, now: datetime | None = None) -> list[str]:
    now = now or utcnow()
    reasons: list[str] = []
    if experiment.opportunity_id:
        opportunity = session.get(Opportunity, experiment.opportunity_id)
    else:
        opportunity = None
    if opportunity and opportunity.scores:
        try:
            average = score_opportunity(opportunity.scores)
        except PolicyError:
            average = None
        if average is not None and average < KILL_SCORE_BELOW and experiment.stage in {
            "validation",
            "build",
            "commercialization",
            "operation",
            "expansion",
        }:
            reasons.append(f"nota média {average} abaixo de {KILL_SCORE_BELOW}")
        if opportunity.scores.get("willingness_to_pay", 10) <= KILL_WILLINGNESS_AT_OR_BELOW:
            reasons.append("disposição a pagar insuficiente")
        if opportunity.scores.get("legal_operational_risk", 10) <= KILL_LEGAL_AT_OR_BELOW:
            reasons.append("risco jurídico ou operacional alto")
    age = now - experiment.updated_at
    if age > timedelta(days=KILL_STALE_DAYS) and experiment.stage not in {"closure", "suspension"}:
        reasons.append(f"sem atualização há mais de {KILL_STALE_DAYS} dias")
    return reasons
