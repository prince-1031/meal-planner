"""约束的公共契约。

约束只读：接收一份菜单与上下文，返回“是否通过 + 原因 + 分数”。
它不查库、不写库，因此可以在测试里裸跑。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Protocol

from app.domain.entities import Ingredient, Member, Recipe, WeeklyMenu


@dataclass(frozen=True, slots=True)
class CheckContext:
    """一次判定需要的全部输入。"""

    recipes: dict[str, Recipe] = field(default_factory=dict)
    members: tuple[Member, ...] = ()
    ingredients: dict[str, Ingredient] = field(default_factory=dict)
    settings: dict = field(default_factory=dict)
    budget: Decimal | None = None


@dataclass(frozen=True, slots=True)
class ConstraintResult:
    passed: bool
    score: int = 0
    reasons: tuple[str, ...] = ()


class Constraint(Protocol):
    name: str

    def check(self, menu: WeeklyMenu, context: CheckContext) -> ConstraintResult: ...
