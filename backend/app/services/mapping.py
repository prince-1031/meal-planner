"""ORM 与领域对象之间的映射。

领域层不依赖 SQLAlchemy，服务层负责在这里做转换。
"""

from __future__ import annotations

from app.domain.entities import (
    Ingredient,
    Meal,
    Member,
    Recipe,
    RecipeItem,
    WeeklyMenu,
)
from app.domain.quantity import Quantity
from app.models import Ingredient as IngredientRow
from app.models import Member as MemberRow
from app.models import Menu as MenuRow
from app.models import Recipe as RecipeRow


def to_quantity(amount, unit, hint) -> Quantity:
    if hint:
        return Quantity.hint_of(hint)
    return Quantity(amount, unit, None)


def domain_ingredient(row: IngredientRow) -> Ingredient:
    return Ingredient(
        id=row.id,
        name=row.name,
        zone=row.zone,
        default_unit=row.default_unit,
        price=row.price,
    )


def domain_recipe(row: RecipeRow) -> Recipe:
    items = tuple(
        RecipeItem(
            ingredient_id=item.ingredient_id,
            quantity=to_quantity(item.amount, item.unit, item.hint),
        )
        for item in row.items
    )
    return Recipe(
        id=row.id,
        name=row.name,
        category=row.category,
        minutes=row.minutes,
        items=items,
        tags=tuple(row.tags or []),
    )


def domain_member(row: MemberRow) -> Member:
    return Member(
        id=row.id,
        name=row.name,
        avoid_ids=frozenset(item.ingredient_id for item in row.avoids),
    )


def domain_menu(row: MenuRow) -> WeeklyMenu:
    return WeeklyMenu(
        id=row.id,
        start_date=row.start_date,
        state=row.state,
        meals=tuple(
            Meal(
                date=meal.date,
                slot=meal.slot,
                recipe_id=meal.recipe_id,
                locked=meal.locked,
                side_ids=tuple(side.recipe_id for side in meal.sides),
            )
            for meal in row.meals
        ),
    )
