"""三条硬约束：不满足就不能出结果。"""

from __future__ import annotations

from app.domain.constraints.base import CheckContext, ConstraintResult
from app.domain.entities import WeeklyMenu

WEEKDAY_LABELS = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")
SLOT_LABELS = {"lunch": "午餐", "dinner": "晚餐"}


def meal_label(date, slot: str) -> str:
    return f"{date.month}月{date.day}日{WEEKDAY_LABELS[date.weekday()]}{SLOT_LABELS.get(slot, slot)}"


class NoRepeatConstraint:
    """同一道菜一周最多出现一次。"""

    name = "不重样"

    def check(self, menu: WeeklyMenu, context: CheckContext) -> ConstraintResult:
        seen: dict[str, str] = {}
        reasons: list[str] = []

        for meal in menu.meals:
            for recipe_id in meal.dish_ids():
                if recipe_id in seen:
                    recipe = context.recipes.get(recipe_id)
                    name = recipe.name if recipe else recipe_id
                    reasons.append(
                        f"「{name}」重复出现：{seen[recipe_id]} 与 {meal_label(meal.date, meal.slot)}"
                    )
                else:
                    seen[recipe_id] = meal_label(meal.date, meal.slot)

        return ConstraintResult(passed=not reasons, reasons=tuple(reasons))


class AvoidDislikedConstraint:
    """不能出现任何成员的忌口食材。"""

    name = "忌口"

    def check(self, menu: WeeklyMenu, context: CheckContext) -> ConstraintResult:
        reasons: list[str] = []

        for meal in menu.meals:
            for recipe_id in meal.dish_ids():
                recipe = context.recipes.get(recipe_id)
                if recipe is None:
                    continue
                for item in recipe.items:
                    for member in context.members:
                        if not member.avoids(item.ingredient_id):
                            continue
                        ingredient = context.ingredients.get(item.ingredient_id)
                        name = ingredient.name if ingredient else item.ingredient_id
                        reasons.append(
                            f"{member.name} 忌口「{name}」，但 {meal_label(meal.date, meal.slot)} 安排了「{recipe.name}」"
                        )

        # 同一条原因只保留一次，避免一份菜单里重复十几遍
        unique = tuple(dict.fromkeys(reasons))
        return ConstraintResult(passed=not unique, reasons=unique)


class TimeLimitConstraint:
    """受限餐次的耗时不能超过阈值。"""

    name = "时长"

    def check(self, menu: WeeklyMenu, context: CheckContext) -> ConstraintResult:
        limit = int(context.settings.get("workdayMinuteLimit", 30))
        rules = context.settings.get("restrictedSlots", ["Mon-Fri:dinner"])
        reasons: list[str] = []

        for meal in menu.meals:
            if not is_restricted(meal.date, meal.slot, rules):
                continue
            for recipe_id in meal.dish_ids():
                recipe = context.recipes.get(recipe_id)
                if recipe is None:
                    continue
                if recipe.minutes > limit:
                    reasons.append(
                        f"{meal_label(meal.date, meal.slot)} 的「{recipe.name}」需要 {recipe.minutes} 分钟，超过 {limit} 分钟"
                    )

        return ConstraintResult(passed=not reasons, reasons=tuple(reasons))


def is_restricted(day, slot: str, rules) -> bool:
    """判断某天某一餐是否受时长限制。"""
    for rule in rules:
        days, _, rule_slot = rule.partition(":")
        if rule_slot and rule_slot != slot:
            continue
        if days == "Mon-Fri" and day.weekday() < 5:
            return True
        if days == "all":
            return True
    return False
