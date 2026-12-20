"""约束判定服务：把 ORM 数据装配成领域上下文，再交给规则。"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.constraints import registry
from app.domain.constraints.base import CheckContext
from app.models import Ingredient, Member, Recipe, Setting
from app.models import Menu as MenuRow
from app.services import mapping


def build_context(session: Session, budget: Decimal | None = None) -> CheckContext:
    recipes = {
        row.id: mapping.domain_recipe(row)
        for row in session.scalars(select(Recipe)).all()
    }
    ingredients = {
        row.id: mapping.domain_ingredient(row)
        for row in session.scalars(select(Ingredient)).all()
    }
    members = tuple(
        mapping.domain_member(row) for row in session.scalars(select(Member)).all()
    )

    setting = session.get(Setting, 1)
    settings = dict(setting.payload) if setting and setting.payload else {}

    return CheckContext(
        recipes=recipes,
        members=members,
        ingredients=ingredients,
        settings=settings,
        budget=budget,
    )


def hard_violations(
    session: Session, menu_row: MenuRow, budget: Decimal | None = None
) -> list[str]:
    context = build_context(session, budget)
    menu = mapping.domain_menu(menu_row)
    _, reasons = registry.check_hard(menu, context)
    return list(reasons)


def score(
    session: Session, menu_row: MenuRow, budget: Decimal | None = None
) -> tuple[int, list[str]]:
    context = build_context(session, budget)
    menu = mapping.domain_menu(menu_row)
    value, notes = registry.score_soft(menu, context)
    return value, list(notes)
