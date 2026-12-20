"""菜单生成：随机重启 + 打分排序。

为什么不用回溯搜索：14 个餐次的约束很松，300 轮随机重启几乎必然出解；
回溯要维护搜索栈，代码量和调试成本高一个量级，收益只在“菜谱极少”时才有。
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.domain.constraints.base import CheckContext
from app.domain.constraints.hard import is_restricted
from app.domain.constraints.registry import check_hard, score_soft
from app.domain.entities import Meal, Recipe, WeeklyMenu
from app.domain.errors import NoSolutionError, NotEnoughRecipesError

SLOTS = ("lunch", "dinner")


@dataclass(frozen=True, slots=True)
class GenerateOptions:
    start_date: date
    days: int = 7
    attempts: int = 300
    candidates: int = 3
    budget: Decimal | None = None
    dishes_per_meal: int = 1

    @property
    def slot_count(self) -> int:
        return self.days * len(SLOTS)

    @property
    def dish_count(self) -> int:
        return self.slot_count * max(1, self.dishes_per_meal)


@dataclass(frozen=True, slots=True)
class Candidate:
    meals: tuple[Meal, ...]
    score: int
    violations: tuple[str, ...]


def _slot_list(start: date, days: int):
    for offset in range(days):
        day = start + timedelta(days=offset)
        for slot in SLOTS:
            yield day, slot


def _contains_avoided(recipe: Recipe, context: CheckContext) -> bool:
    return any(
        item.ingredient_id in member.avoid_ids
        for item in recipe.items
        for member in context.members
    )


def _fits_time(recipe: Recipe, day: date, slot: str, settings: dict) -> bool:
    rules = settings.get("restrictedSlots", ["Mon-Fri:dinner"])
    if not is_restricted(day, slot, rules):
        return True
    return recipe.minutes <= int(settings.get("workdayMinuteLimit", 30))


def generate(
    recipes: dict[str, Recipe],
    context: CheckContext,
    options: GenerateOptions,
    seed: int,
    locked_meals: tuple[Meal, ...] = (),
) -> list[Candidate]:
    rng = random.Random(seed)
    slots = list(_slot_list(options.start_date, options.days))
    locked_by_slot = {(meal.date, meal.slot): meal for meal in locked_meals}
    locked_ids = {dish for meal in locked_meals for dish in meal.dish_ids()}

    pool = [
        recipe
        for recipe in recipes.values()
        if recipe.minutes > 0 and not _contains_avoided(recipe, context)
    ]
    pool.sort(key=lambda recipe: recipe.id)

    free_slots = [slot for slot in slots if slot not in locked_by_slot]
    free_dishes = len(free_slots) * max(1, options.dishes_per_meal)
    available = len([recipe for recipe in pool if recipe.id not in locked_ids])
    if available < free_dishes:
        raise NotEnoughRecipesError(
            f"可用菜谱只有 {available} 道，至少需要 {free_dishes} 道",
            hint="补充菜谱，或放宽成员的忌口条件；也可以先解锁部分餐次",
            context={"available": available, "required": free_dishes},
        )

    per_meal = max(1, options.dishes_per_meal)
    eligible = {
        slot: [recipe for recipe in pool
               if recipe.id not in locked_ids
               and _fits_time(recipe, slot[0], slot[1], context.settings)]
        for slot in free_slots
    }
    # 当前规则下受限餐次共享快手菜池，先检查数量并优先安排这些餐次。
    restricted = [slot for slot in free_slots
                  if is_restricted(slot[0], slot[1], context.settings.get(
                      "restrictedSlots", ["Mon-Fri:dinner"]))]
    if restricted:
        required = len(restricted) * per_meal
        available_quick = len(eligible[restricted[0]])
        if available_quick < required:
            raise NoSolutionError(
                f"受限餐次需要 {required} 道不重复的快手菜，目前只有 {available_quick} 道",
                hint="增加符合耗时和忌口条件的菜谱，或提高工作日耗时上限",
                context={"available": available_quick, "required": required},
            )
    planning_slots = sorted(slots, key=lambda slot: len(eligible.get(slot, ())))
    slot_order = {slot: index for index, slot in enumerate(slots)}
    failures: dict[str, int] = {}
    results: list[Candidate] = []

    for _ in range(max(1, options.attempts)):
        used: set[str] = set(locked_ids)
        meals: list[Meal] = []

        for day, slot in planning_slots:
            locked_meal = locked_by_slot.get((day, slot))
            if locked_meal is not None:
                meals.append(locked_meal)
                continue

            picked: list[Recipe] = []
            categories: set[str] = set()

            for _ in range(per_meal):
                candidates = [
                    recipe
                    for recipe in eligible[(day, slot)]
                    if recipe.id not in used
                ]
                if not candidates:
                    break
                # 一餐多菜时，第一道优先荤菜，避免排出"全素"的一餐
                if not picked and per_meal >= 2:
                    protein = [
                        recipe for recipe in candidates if recipe.category == "荤菜"
                    ]
                    if protein:
                        candidates = protein
                # 先保证一餐里类别有变化：优先没出现过的类别
                preferred = [
                    recipe for recipe in candidates if recipe.category not in categories
                ] or candidates
                recipe = preferred[rng.randrange(len(preferred))]
                picked.append(recipe)
                categories.add(recipe.category)
                used.add(recipe.id)

            if len(picked) < per_meal:
                break

            meals.append(
                Meal(
                    date=day,
                    slot=slot,
                    recipe_id=picked[0].id,
                    side_ids=tuple(recipe.id for recipe in picked[1:]),
                )
            )
        else:
            meals.sort(key=lambda meal: slot_order[(meal.date, meal.slot)])
            menu = WeeklyMenu(
                id="candidate",
                start_date=options.start_date,
                meals=tuple(meals),
            )
            passed, reasons = check_hard(menu, context)
            if not passed:
                for reason in reasons:
                    key = reason.split("：")[0][:24]
                    failures[key] = failures.get(key, 0) + 1
                continue

            score, notes = score_soft(menu, context)
            results.append(Candidate(meals=tuple(meals), score=score, violations=notes))

    if not results:
        detail = "；".join(f"{name} 失败 {count} 次" for name, count in sorted(failures.items()))
        raise NoSolutionError(
            "排不出满足全部硬约束的菜单",
            hint=f"尝试 {options.attempts} 次仍无解" + (f"：{detail}" if detail else ""),
            context={"attempts": options.attempts},
        )

    results.sort(
        key=lambda c: (-c.score, tuple(dish for m in c.meals for dish in m.dish_ids()))
    )

    unique: list[Candidate] = []
    seen: set[tuple[tuple[str, ...], ...]] = set()
    for candidate in results:
        # 相同的菜安排在不同日期也是不同方案；同餐内调换顺序则不算。
        key = tuple(tuple(sorted(meal.dish_ids())) for meal in candidate.meals)
        if key in seen:
            continue
        seen.add(key)
        unique.append(candidate)
        if len(unique) >= options.candidates:
            break

    return unique
