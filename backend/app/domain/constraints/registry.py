"""约束注册表：显式列出，不做插件扫描。"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.domain.constraints.base import CheckContext
from app.domain.pricing import Estimate, PriceBook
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


def check_hard(menu: WeeklyMenu, context: CheckContext) -> tuple[bool, tuple[str, ...]]:
    reasons: list[str] = []
    for constraint in hard_constraints():
        result = constraint.check(menu, context)
        if not result.passed:
            reasons.extend(result.reasons)

    unique = tuple(dict.fromkeys(reasons))
    return (not unique, unique)


@dataclass(frozen=True, slots=True)
class Factor:
    key: str
    label: str
    weight: float
    score: int | None


@dataclass(frozen=True, slots=True)
class Scorecard:
    total: int
    factors: tuple[Factor, ...]
    reasons: tuple[str, ...]
    estimate: Estimate
    budget: Decimal | None
    budget_status: Literal["unset", "within", "over", "unknown"]


class MenuScorer:
    """Scoring and the user-facing explanation share the same evaluation."""

    def __init__(self, context: CheckContext):
        self.context = context
        self.prices = PriceBook(context)
        self.preferences = (("taste", TasteVarietyConstraint()), ("reuse", ReuseConstraint()))

    def evaluate(self, menu: WeeklyMenu) -> Scorecard:
        ctx = self.context
        weights = ctx.settings.get("softWeights", {})
        estimate = self.prices.estimate(menu)
        factors: list[Factor] = []
        notes: list[str] = []
        status = "unset"
        if ctx.budget is not None:
            if estimate.subtotal > ctx.budget:
                status = "over"
            else:
                status = "unknown" if estimate.gaps else "within"
            result = BudgetConstraint().evaluate(estimate, ctx.budget)
            weight = max(0.0, float(weights.get("budget", 1)))
            score = None if status == "unknown" else result.score
            factors.append(Factor("budget", "预算", weight, score))
            if weight:
                notes.extend(result.reasons)
        for key, constraint in self.preferences:
            weight = max(0.0, float(weights.get(key, 1)))
            if weight:
                result = constraint.check(menu, ctx)
                factors.append(Factor(key, constraint.name, weight, result.score))
                notes.extend(result.reasons)
        active = [f for f in factors if f.score is not None and f.weight > 0]
        weight_sum = sum(f.weight for f in active)
        total = round(sum(f.score * f.weight for f in active) / weight_sum) if active else 0
        return Scorecard(total, tuple(factors), tuple(notes), estimate, ctx.budget, status)


def score_soft(menu: WeeklyMenu, context: CheckContext) -> tuple[int, tuple[str, ...]]:
    card = MenuScorer(context).evaluate(menu)
    return card.total, card.reasons
