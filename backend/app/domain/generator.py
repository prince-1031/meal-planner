"""在固定的可行菜谱池中按种子抽样，按软约束排序并去重。"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from app.domain.constraints.base import CheckContext
from app.domain.constraints.hard import is_restricted
from app.domain.constraints.registry import MenuScorer, Scorecard, check_hard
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
    card: Scorecard

    @property
    def score(self) -> int:
        return self.card.total

    @property
    def violations(self) -> tuple[str, ...]:
        return self.card.reasons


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


def _validate_locked(meals: tuple[Meal, ...], context: CheckContext, start: date) -> None:
    """锁定项不会被随机替换，冲突无法通过增加重试次数解决。"""
    if not meals:
        return
    passed, reasons = check_hard(WeeklyMenu("locked", start, meals), context)
    if not passed:
        raise NoSolutionError(
            "锁定餐次与当前规则冲突",
            hint=f"{reasons[0]}。请先解锁相关餐次，再重新生成",
            context={"lockedSlots": [meal.key() for meal in meals], "reasons": list(reasons)},
        )


def _eligible_pools(
    recipes: dict[str, Recipe],
    context: CheckContext,
    free_slots: list[tuple[date, str]],
    locked_ids: set[str],
    per_meal: int,
) -> dict[tuple[date, str], list[Recipe]]:
    # 所有受限餐次共用同一时间上限。两组候选只读，抽样时另行跟踪已用菜品。
    pool = sorted(
        (
            recipe
            for recipe in recipes.values()
            if recipe.id not in locked_ids
            and recipe.minutes > 0
            and not _contains_avoided(recipe, context)
        ),
        key=lambda recipe: recipe.id,
    )
    required = len(free_slots) * per_meal
    if len(pool) < required:
        raise NotEnoughRecipesError(
            f"可用菜谱只有 {len(pool)} 道，至少需要 {required} 道",
            hint="请补充符合成员忌口条件的菜谱，或减少排餐天数",
            context={"available": len(pool), "required": required},
        )

    rules = context.settings.get("restrictedSlots", ["Mon-Fri:dinner"])
    restricted = {slot for slot in free_slots if is_restricted(*slot, rules)}
    limit = int(context.settings.get("workdayMinuteLimit", 30))
    quick = [recipe for recipe in pool if recipe.minutes <= limit]
    required = len(restricted) * per_meal
    if len(quick) < required:
        raise NoSolutionError(
            f"受限餐次需要 {required} 道不重复的快手菜，目前只有 {len(quick)} 道",
            hint="增加符合耗时和忌口条件的菜谱，或提高工作日耗时上限",
            context={"available": len(quick), "required": required},
        )
    return {slot: quick if slot in restricted else pool for slot in free_slots}


def _pick_dishes(
    pool: list[Recipe], used: set[str], count: int, rng: random.Random
) -> tuple[str, ...]:
    """从当前餐次的候选池选菜，荤素搭配仅是偏好。"""
    picked: list[str] = []
    categories: set[str] = set()
    for _ in range(count):
        candidates = [recipe for recipe in pool if recipe.id not in used]
        if not candidates:
            return ()
        if not picked and count >= 2:
            candidates = [r for r in candidates if r.category == "荤菜"] or candidates
        preferred = [r for r in candidates if r.category not in categories]
        recipe = rng.choice(preferred or candidates)
        picked.append(recipe.id)
        categories.add(recipe.category)
        used.add(recipe.id)
    return tuple(picked)


def generate(
    recipes: dict[str, Recipe],
    context: CheckContext,
    options: GenerateOptions,
    seed: int,
    locked_meals: tuple[Meal, ...] = (),
) -> list[Candidate]:
    rng = random.Random(seed)
    slots = list(_slot_list(options.start_date, options.days))
    in_range = set(slots)
    locked_by_slot = {
        (meal.date, meal.slot): meal for meal in locked_meals if (meal.date, meal.slot) in in_range
    }
    locked_meals = tuple(locked_by_slot.values())
    locked_ids = {dish for meal in locked_meals for dish in meal.dish_ids()}

    _validate_locked(locked_meals, context, options.start_date)
    free_slots = [slot for slot in slots if slot not in locked_by_slot]
    per_meal = max(1, options.dishes_per_meal)
    eligible = _eligible_pools(recipes, context, free_slots, locked_ids, per_meal)
    planning_slots = sorted(free_slots, key=lambda slot: len(eligible[slot]))
    slot_order = {slot: index for index, slot in enumerate(slots)}
    failures: dict[str, int] = {}
    results: list[Candidate] = []

    scorer = MenuScorer(context)
    attempts = max(1, options.attempts) if free_slots else 1
    for _ in range(attempts):
        used: set[str] = set(locked_ids)
        meals = list(locked_by_slot.values())

        for day, slot in planning_slots:
            dishes = _pick_dishes(eligible[(day, slot)], used, per_meal, rng)
            if not dishes:
                break
            meals.append(Meal(day, slot, dishes[0], side_ids=dishes[1:]))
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

            results.append(Candidate(menu.meals, scorer.evaluate(menu)))

    if not results:
        detail = "；".join(f"{name} 失败 {count} 次" for name, count in sorted(failures.items()))
        raise NoSolutionError(
            "排不出满足全部硬约束的菜单",
            hint=f"尝试 {attempts} 次仍无解" + (f"：{detail}" if detail else ""),
            context={"attempts": attempts},
        )

    results.sort(key=lambda c: (-c.score, tuple(dish for m in c.meals for dish in m.dish_ids())))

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
