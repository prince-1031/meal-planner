"""三条软约束：只影响排序与提示，不淘汰结果。"""

from __future__ import annotations

from collections import Counter
from decimal import Decimal

from app.domain.constraints.base import CheckContext, ConstraintResult
from app.domain.entities import Recipe, WeeklyMenu
from app.domain.units import Dimension, get_unit


def recipe_cost(recipe: Recipe, context: CheckContext) -> Decimal:
    """按食材默认单位计价；单位维度不一致或未填单价时跳过。"""
    total = Decimal("0")
    for item in recipe.items:
        quantity = item.quantity
        if quantity.is_hint():
            continue
        ingredient = context.ingredients.get(item.ingredient_id)
        if ingredient is None or ingredient.price is None:
            continue
        default = get_unit(ingredient.default_unit)
        if quantity.dimension is not default.dimension:
            continue
        # 没有每个食材的切分比例，不能用“个”的单价估算“片”。
        if default.dimension is Dimension.COUNT and quantity.unit_id != default.id:
            continue
        amount = quantity.to_base() / default.factor
        total += amount * ingredient.price
    return total * context.serving_ratio


class BudgetConstraint:
    """预算：不超支满分，超支按比例扣分。"""

    name = "预算"

    def check(self, menu: WeeklyMenu, context: CheckContext) -> ConstraintResult:
        if context.budget is None:
            return ConstraintResult(passed=True, score=100)

        total = sum(
            (
                recipe_cost(context.recipes[recipe_id], context)
                for meal in menu.meals
                for recipe_id in meal.dish_ids()
                if recipe_id in context.recipes
            ),
            Decimal("0"),
        )
        if total <= context.budget:
            return ConstraintResult(passed=True, score=100)

        over_ratio = (total - context.budget) / context.budget * 100
        score = max(0, int(100 - over_ratio))
        return ConstraintResult(
            passed=True,
            score=score,
            reasons=(f"预估花费 {total:.0f} 元，超出预算 {total - context.budget:.0f} 元",),
        )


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
