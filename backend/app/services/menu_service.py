"""菜单用例：创建、替换餐次、锁定、确认。

状态机（见《03》3.10）：
    draft --确认--> confirmed --生成清单--> listed
    confirmed / listed --任何编辑--> draft
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.errors import NotFoundError, StateError, ValidationError
from app.domain.constraints.registry import check_hard
from app.domain.entities import Meal as DomainMeal
from app.domain.entities import WeeklyMenu
from app.domain.generator import GenerateOptions
from app.domain.generator import generate as generate_candidates
from app.models import Meal, MealSide, Menu, Setting, ShoppingList
from app.repositories import catalog
from app.schemas_generate import (
    ApplyIn,
    CandidateMealOut,
    CandidateOut,
    CostOut,
    FactorOut,
    PriceGapOut,
    GenerateIn,
    GenerateOut,
)
from app.schemas_menu import DishIn, MealOut, MenuCreateIn, MenuOut, LockIn, ReplaceIn
from app.services import constraint_service

SLOTS = ("lunch", "dinner")


def invalidate_lists(session: Session) -> None:
    """菜单一变，已生成的清单就过期。"""
    for row in session.scalars(select(ShoppingList)).all():
        row.state = "stale"


def current(session: Session) -> Menu | None:
    return session.scalar(select(Menu).order_by(Menu.start_date.desc()).limit(1))


def require_menu(session: Session) -> Menu:
    menu = current(session)
    if menu is None:
        raise NotFoundError(
            "还没有菜单",
            hint="先创建或生成一周菜单",
        )
    return menu


def create(session: Session, payload: MenuCreateIn) -> Menu:
    """新建一周菜单；会覆盖已有菜单（系统只保留当前一周）。"""
    invalidate_lists(session)
    for old in session.scalars(select(Menu)).all():
        session.delete(old)
    session.flush()

    menu = Menu(
        id=f"m_{uuid4().hex[:10]}",
        start_date=payload.start_date,
        days=payload.days,
        state="draft",
    )
    for offset in range(payload.days):
        day = payload.start_date + timedelta(days=offset)
        for slot in SLOTS:
            menu.meals.append(Meal(date=day, slot=slot, recipe_id=None, locked=False))

    session.add(menu)
    session.flush()
    return menu


def find_meal(menu: Menu, day: date, slot: str) -> Meal:
    for meal in menu.meals:
        if meal.date == day and meal.slot == slot:
            return meal
    raise NotFoundError(
        f"菜单里没有 {day.isoformat()} 的该餐",
        hint="请检查日期与餐次是否正确",
        context={"date": day.isoformat(), "slot": slot},
    )


def required_dishes(session: Session) -> int:
    """每餐应有的菜数：人数 + 1；没设置人数时按 1 道兼容旧数据。"""
    setting = session.get(Setting, 1)
    payload = dict(setting.payload or {}) if setting is not None else {}
    people = payload.get("people")
    return max(1, int(people) + 1) if people else 1


def _dish_count(meal: Meal) -> int:
    return (1 if meal.recipe_id else 0) + len(meal.sides)


def replace(session: Session, payload: ReplaceIn) -> Menu:
    menu = require_menu(session)
    meal = find_meal(menu, payload.date, payload.slot)

    if meal.locked:
        raise StateError(
            "该餐已锁定，不能替换",
            hint="先解锁再换菜",
            context={"date": payload.date.isoformat(), "slot": payload.slot},
        )

    recipe = catalog.get_recipe(session, payload.recipe_id)
    if recipe is None:
        raise NotFoundError(
            "菜谱不存在",
            hint="刷新页面后再试",
            context={"recipeId": payload.recipe_id},
        )

    if any(side.recipe_id == recipe.id for side in meal.sides):
        raise ValidationError(
            "这道菜已经在餐里了",
            hint="从配菜里去掉后再设为主菜",
            context={"recipeId": payload.recipe_id},
        )

    meal.recipe_id = recipe.id
    menu.state = "draft"
    invalidate_lists(session)
    session.flush()

    violations = constraint_service.hard_violations(session, menu)
    if violations:
        raise StateError(
            "这次替换违反了规则",
            hint="；".join(violations[:3]),
            context={"violations": violations},
        )

    return menu


def add_dish(session: Session, payload: DishIn) -> Menu:
    """给某一餐加一道菜；空餐时第一道自动成为主菜。"""
    menu = require_menu(session)
    meal = find_meal(menu, payload.date, payload.slot)
    if meal.locked:
        raise StateError(
            "该餐已锁定，不能加菜",
            hint="先解锁再调整",
            context={"date": payload.date.isoformat(), "slot": payload.slot},
        )

    recipe = catalog.get_recipe(session, payload.recipe_id)
    if recipe is None:
        raise NotFoundError(
            "菜谱不存在",
            hint="刷新页面后再试",
            context={"recipeId": payload.recipe_id},
        )

    if recipe.id == meal.recipe_id or any(side.recipe_id == recipe.id for side in meal.sides):
        raise ValidationError(
            "这道菜已经在餐里了",
            hint="换一道试试",
            context={"recipeId": payload.recipe_id},
        )

    if meal.recipe_id is None:
        meal.recipe_id = recipe.id
    else:
        meal.sides.append(MealSide(recipe_id=recipe.id, position=len(meal.sides) + 1))

    menu.state = "draft"
    invalidate_lists(session)
    session.flush()

    violations = constraint_service.hard_violations(session, menu)
    if violations:
        raise StateError(
            "这次加菜违反了规则",
            hint="；".join(violations[:3]),
            context={"violations": violations},
        )
    return menu


def remove_dish(session: Session, payload: DishIn) -> Menu:
    """从某一餐去掉一道菜；去掉主菜时用第一道配菜补位。"""
    menu = require_menu(session)
    meal = find_meal(menu, payload.date, payload.slot)
    if meal.locked:
        raise StateError(
            "该餐已锁定，不能减菜",
            hint="先解锁再调整",
            context={"date": payload.date.isoformat(), "slot": payload.slot},
        )

    if meal.recipe_id == payload.recipe_id:
        if meal.sides:
            first = meal.sides.pop(0)
            meal.recipe_id = first.recipe_id
        else:
            meal.recipe_id = None
    else:
        matched = [side for side in meal.sides if side.recipe_id == payload.recipe_id]
        if not matched:
            raise NotFoundError(
                "这一餐没有这道菜",
                hint="刷新页面后再试",
                context={"recipeId": payload.recipe_id},
            )
        for side in matched:
            meal.sides.remove(side)

    for position, side in enumerate(meal.sides, start=1):
        side.position = position

    menu.state = "draft"
    invalidate_lists(session)
    session.flush()
    return menu


def set_locked(session: Session, payload: LockIn) -> Menu:
    menu = require_menu(session)
    meal = find_meal(menu, payload.date, payload.slot)

    if payload.locked and not meal.recipe_id:
        raise ValidationError(
            "空餐不能锁定",
            hint="先给这一餐选一道菜",
            context={"date": payload.date.isoformat(), "slot": payload.slot},
        )

    meal.locked = payload.locked
    session.flush()
    return menu


def confirm(session: Session) -> Menu:
    menu = require_menu(session)
    missing = [meal for meal in menu.meals if not meal.recipe_id]
    if missing:
        raise StateError(
            f"还有 {len(missing)} 餐没有安排",
            hint="把所有餐次填满后再确认",
            context={"missing": len(missing)},
        )

    required = required_dishes(session)
    short = [meal for meal in menu.meals if _dish_count(meal) < required]
    if short:
        raise StateError(
            f"还有 {len(short)} 餐没排够 {required} 道菜",
            hint=f"每餐菜数 = 用餐人数 + 1，当前需要 {required} 道；用选菜页补齐后再确认",
            context={"short": len(short), "required": required},
        )

    violations = constraint_service.hard_violations(session, menu)
    if violations:
        raise StateError(
            "菜单还不满足规则，不能确认",
            hint="；".join(violations[:3]),
            context={"violations": violations},
        )

    menu.state = "confirmed"
    session.flush()
    return menu


def to_out(menu: Menu) -> MenuOut:
    return MenuOut(
        id=menu.id,
        start_date=menu.start_date,
        state=menu.state,
        meals=[
            MealOut(
                date=meal.date,
                slot=meal.slot,
                recipe_id=meal.recipe_id,
                side_ids=[side.recipe_id for side in meal.sides],
                locked=meal.locked,
            )
            for meal in sorted(
                menu.meals,
                key=lambda m: (m.date, 0 if m.slot == "lunch" else 1),
            )
        ],
    )


def generate(session: Session, payload: GenerateIn) -> GenerateOut:
    """生成候选菜单，不落库；由用户选定后再调用 apply。"""
    context = constraint_service.build_context(session, payload.budget)
    seed = payload.seed if payload.seed is not None else random.randrange(1, 1_000_000)

    people = context.settings.get("people")
    options = GenerateOptions(
        start_date=payload.start_date,
        days=payload.days,
        attempts=payload.attempts,
        candidates=payload.candidates,
        budget=payload.budget,
        dishes_per_meal=max(1, int(people) + 1) if people else 1,
    )

    locked_meals: tuple[DomainMeal, ...] = ()
    menu = current(session)
    if menu is not None:
        end = payload.start_date + timedelta(days=payload.days - 1)
        locked_meals = tuple(
            DomainMeal(
                date=row.date,
                slot=row.slot,
                recipe_id=row.recipe_id,
                side_ids=tuple(side.recipe_id for side in row.sides),
            )
            for row in menu.meals
            if row.locked and row.recipe_id and payload.start_date <= row.date <= end
        )

    candidates = generate_candidates(
        context.recipes,
        context,
        options,
        seed,
        locked_meals=locked_meals,
    )

    return GenerateOut(
        seed=seed,
        candidates=[
            CandidateOut(
                score=candidate.score,
                factors=[
                    FactorOut.model_validate(factor, from_attributes=True)
                    for factor in candidate.card.factors
                ],
                cost=CostOut(
                    subtotal=candidate.card.estimate.subtotal,
                    budget=candidate.card.budget,
                    status=candidate.card.budget_status,
                    gaps=[
                        PriceGapOut.model_validate(gap, from_attributes=True)
                        for gap in candidate.card.estimate.gaps
                    ],
                ),
                violations=list(candidate.violations),
                meals=[
                    CandidateMealOut(
                        date=meal.date,
                        slot=meal.slot,
                        recipe_id=meal.recipe_id or "",
                        side_ids=list(meal.side_ids),
                    )
                    for meal in candidate.meals
                ],
            )
            for candidate in candidates
        ],
    )


def apply(session: Session, payload: ApplyIn) -> Menu:
    """Validate exactly what the user previewed before replacing the current week."""
    wanted = {(meal.date, meal.slot): meal for meal in payload.meals}
    expected = {
        (payload.start_date + timedelta(days=day), slot)
        for day in range(payload.days)
        for slot in SLOTS
    }
    if len(wanted) != len(payload.meals) or set(wanted) != expected:
        raise ValidationError("候选餐次重复、缺失或日期不符", hint="请按当前起始日期重新生成")

    previous = current(session)
    locked = {
        (row.date, row.slot): (row.recipe_id, *(side.recipe_id for side in row.sides))
        for row in (previous.meals if previous else [])
        if row.locked and row.recipe_id and (row.date, row.slot) in expected
    }
    context = constraint_service.build_context(session)
    domain_meals = []
    for key, entry in wanted.items():
        ids = (entry.recipe_id, *entry.side_ids)
        if key in locked and ids != locked[key]:
            raise StateError("锁定餐次已变化", hint="重新生成候选，保留最新锁定的菜品")
        if any(rid not in context.recipes for rid in ids):
            raise StateError("候选中的菜谱已不可用", hint="刷新菜谱后重新生成")
        domain_meals.append(
            DomainMeal(
                entry.date,
                entry.slot,
                entry.recipe_id,
                locked=key in locked,
                side_ids=tuple(entry.side_ids),
            )
        )

    _, violations = check_hard(
        WeeklyMenu("preview", payload.start_date, tuple(domain_meals)), context
    )
    if violations:
        raise StateError(
            "这套菜单不满足规则，无法采用",
            hint="；".join(violations[:3]),
            context={"violations": list(violations)},
        )

    menu = create(session, MenuCreateIn(start_date=payload.start_date, days=payload.days))
    for row in menu.meals:
        key = row.date, row.slot
        entry = wanted[key]
        row.recipe_id = entry.recipe_id
        row.locked = key in locked
        row.sides = [
            MealSide(recipe_id=rid, position=i) for i, rid in enumerate(entry.side_ids, start=1)
        ]
    session.flush()
    return menu
