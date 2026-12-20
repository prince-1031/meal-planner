"""约束注册表：显式列出，不做插件扫描。"""

from __future__ import annotations

from app.domain.constraints.base import CheckContext, ConstraintResult
from app.domain.constraints.hard import (
    AvoidDislikedConstraint,
    NoRepeatConstraint,
    TimeLimitConstraint,
)
from app.domain.constraints.soft import (
    BudgetConstraint,
    ReuseConstraint,
    TasteVarietyConstraint,
)
from app.domain.entities import WeeklyMenu


def hard_constraints() -> tuple:
    return (NoRepeatConstraint(), AvoidDislikedConstraint(), TimeLimitConstraint())


def soft_constraints() -> tuple:
    return (BudgetConstraint(), TasteVarietyConstraint(), ReuseConstraint())


def check_hard(menu: WeeklyMenu, context: CheckContext) -> tuple[bool, tuple[str, ...]]:
    reasons: list[str] = []
    for constraint in hard_constraints():
        result = constraint.check(menu, context)
        if not result.passed:
            reasons.extend(result.reasons)

    unique = tuple(dict.fromkeys(reasons))
    return (not unique, unique)


def score_soft(menu: WeeklyMenu, context: CheckContext) -> tuple[int, tuple[str, ...]]:
    """加权平均分（0–100）。未设置预算时，预算项不参与。"""
    weights = context.settings.get("softWeights", {})
    entries = [
        ("budget", BudgetConstraint()),
        ("taste", TasteVarietyConstraint()),
        ("reuse", ReuseConstraint()),
    ]

    total_score = 0.0
    total_weight = 0.0
    notes: list[str] = []

    for key, constraint in entries:
        if key == "budget" and context.budget is None:
            continue
        weight = float(weights.get(key, 1.0))
        if weight <= 0:
            continue

        result = constraint.check(menu, context)
        total_score += result.score * weight
        total_weight += weight
        notes.extend(result.reasons)

    if total_weight == 0:
        return (0, tuple(notes))
    return (round(total_score / total_weight), tuple(dict.fromkeys(notes)))
