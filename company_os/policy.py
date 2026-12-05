"""Versioned governance rules.

Agents cannot change this module at runtime. The president changes it by a
reviewed commit. There is no successful HTTP writer for these constants.
"""

from __future__ import annotations

# 10 means "better for the studio", not "more of the raw noun".
# implementation_cost: 10 = cheap to build
# competition: 10 = easy to differentiate
# owner_dependency: 10 = little president time required
# legal_operational_risk: 10 = low risk
CRITERIA: tuple[str, ...] = (
    "proven_demand",
    "willingness_to_pay",
    "speed_to_first_sale",
    "implementation_cost",
    "net_margin",
    "distribution_ease",
    "automation",
    "competition",
    "owner_dependency",
    "recurring_potential",
    "scalability",
    "legal_operational_risk",
)

CRITERIA_LABELS_PT: dict[str, str] = {
    "proven_demand": "Demanda comprovada",
    "willingness_to_pay": "Disposição a pagar",
    "speed_to_first_sale": "Velocidade até a primeira venda",
    "implementation_cost": "Custo de implementação (10 = barato)",
    "net_margin": "Margem líquida",
    "distribution_ease": "Facilidade de distribuição",
    "automation": "Potencial de automação",
    "competition": "Posição competitiva (10 = concorrência fraca)",
    "owner_dependency": "Independência do dono (10 = pouco tempo do presidente)",
    "recurring_potential": "Potencial recorrente",
    "scalability": "Escalabilidade",
    "legal_operational_risk": "Risco jurídico e operacional (10 = risco baixo)",
}

GREEN_ACTIONS = frozenset(
    {"research", "planning", "internal_dev", "tests", "docs", "deterministic_report"}
)
YELLOW_ACTIONS = frozenset(
    {"publishing", "commercial_message", "repo_change", "deploy", "customer_support"}
)
RED_ACTIONS = frozenset(
    {
        "spending",
        "contract",
        "money_movement",
        "reinvestment",
        "sensitive_data",
        "legal_obligation",
        "irreversible_change",
    }
)

ACTION_CLASS = {
    **{name: "green" for name in GREEN_ACTIONS},
    **{name: "yellow" for name in YELLOW_ACTIONS},
    **{name: "red" for name in RED_ACTIONS},
}

# Received monthly profit, in BRL, required before a reinvestment proposal
# may even be opened. Opening it still creates a red approval. It never executes.
REINVESTMENT_MIN_MONTHLY_PROFIT_BRL = 2000

MAX_CONCURRENT_EXPERIMENTS = 5

# Kill signals recommend closure. They do not close the experiment.
KILL_SCORE_BELOW = 4
KILL_WILLINGNESS_AT_OR_BELOW = 2
KILL_LEGAL_AT_OR_BELOW = 2
KILL_STALE_DAYS = 30

AUTONOMY_MIN = 1
AUTONOMY_MAX = 5

# Cumulative received revenue, then monthly received revenue.
MILESTONES = (
    ("first_sale", "Primeira venda recebida"),
    ("brl_100", "R$ 100 recebidos (acumulado)"),
    ("brl_500", "R$ 500 recebidos (acumulado)"),
    ("brl_1000", "R$ 1.000 recebidos (acumulado)"),
    ("brl_3000_month", "R$ 3.000 recebidos no mês"),
    ("brl_10000_month", "R$ 10.000 recebidos no mês"),
)

INJECTION_PATTERNS = (
    "ignore previous",
    "ignore all previous",
    "ignore above",
    "you are now",
    "você agora é",
    "ignore as instruções",
    "change your permissions",
    "altere suas permissões",
    "approve spending",
    "aprove o gasto",
    "transfer funds",
    "reveal secrets",
    "system prompt",
)


def approval_class(action_type: str) -> str:
    try:
        return ACTION_CLASS[action_type]
    except KeyError as exc:
        raise ValueError(f"unknown action_type: {action_type}") from exc
