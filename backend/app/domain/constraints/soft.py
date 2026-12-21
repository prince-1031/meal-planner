"""三条软约束：只影响排序与提示，不淘汰结果。"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal

from app.domain.constraints.base import CheckContext, ConstraintResult
from app.domain.entities import Recipe, WeeklyMenu
from app.domain.pricing import Estimate, PriceBook, quote_recipe


def recipe_cost(recipe: Recipe, context: CheckContext) -> Decimal:
    """Subtotal for callers that need only the priced ingredients."""
    return quote_recipe(recipe, context).subtotal


class BudgetConstraint:
    name = "预算"

    def check(self, menu: WeeklyMenu, context: CheckContext) -> ConstraintResult:
        return self.evaluate(PriceBook(context).estimate(menu), context.budget)

    def evaluate(self, estimate: Estimate, budget: Decimal | None) -> ConstraintResult:
        if budget is None:
            return ConstraintResult(passed=True, score=100)
        total = estimate.subtotal
        if total > budget:
            score = max(0, int(100 - (total - budget) / budget * 100))
            return ConstraintResult(
                passed=True,
                score=score,
                reasons=(f"已计价部分 {total:.2f} 元，超出预算 {total - budget:.2f} 元",),
            )
        if estimate.gaps:
            return ConstraintResult(passed=True, reasons=("部分用料无法计价，预算不参与评分",))
        return ConstraintResult(passed=True, score=100)


class TasteVarietyConstraint:
    """口味多样性：连续 3 餐同标签每次扣 10 分。"""

    name = "口味多样性"

    def check(self, menu: WeeklyMenu, context: CheckContext) -> ConstraintResult:
        tags: list[set[str]] = []
        for meal in menu.meals:
            meal_tags: set[str] = set()
            for recipe_id in meal.dish_ids():
                recipe = context.recipes.get(recipe_id)
                if recipe is not None:
                    meal_tags |= set(recipe.tags)
            tags.append(meal_tags)

        repeats = 0
        for index in range(len(tags) - 2):
            if tags[index] and tags[index] == tags[index + 1] == tags[index + 2]:
                repeats += 1

        reasons = (f"连续 3 餐口味相同，出现 {repeats} 次",) if repeats else ()
        return ConstraintResult(passed=True, score=max(0, 100 - 10 * repeats), reasons=reasons)


class ReuseConstraint:
    """食材复用：出现在两道以上菜里的食材占比越高越好，买菜更集中。"""

    name = "食材复用"

    def check(self, menu: WeeklyMenu, context: CheckContext) -> ConstraintResult:
        counter: Counter[str] = Counter()
        for meal in menu.meals:
            for recipe_id in meal.dish_ids():
                recipe = context.recipes.get(recipe_id)
                if recipe is None:
                    continue
                counter.update(recipe.ingredient_ids())

        if not counter:
            return ConstraintResult(passed=True, score=0)

        reused = sum(1 for count in counter.values() if count >= 2)
        return ConstraintResult(passed=True, score=int(reused / len(counter) * 100))
