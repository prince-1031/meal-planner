"""食材用例：新增、查询、删除（含引用保护）。"""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from sqlalchemy.orm import Session

from app.domain.errors import DuplicateError, NotFoundError, ReferencedError
from app.domain.units import get_unit
from app.models import Ingredient
from app.repositories import catalog
from app.schemas import IngredientIn


def list_all(session: Session, zone: str | None = None) -> list[Ingredient]:
    return catalog.list_ingredients(session, zone)


def create(session: Session, payload: IngredientIn) -> Ingredient:
    if catalog.find_ingredient_by_name(session, payload.name) is not None:
        raise DuplicateError(
            f"食材「{payload.name}」已存在",
            hint="换一个名字，或直接使用已有食材",
            context={"name": payload.name},
        )

    unit = get_unit(payload.default_unit)
    ingredient = Ingredient(
        id=f"i_{uuid4().hex[:10]}",
        name=payload.name,
        zone=payload.zone,
        default_unit=unit.id,
        price=Decimal(payload.price) if payload.price else None,
    )
    return catalog.add_ingredient(session, ingredient)


def remove(session: Session, ingredient_id: str) -> None:
    ingredient = catalog.get_ingredient(session, ingredient_id)
    if ingredient is None:
        raise NotFoundError(
            "食材不存在",
            hint="刷新页面后再试",
            context={"ingredientId": ingredient_id},
        )

    used_by = catalog.recipes_using(session, ingredient_id)
    if used_by:
        names = "、".join(recipe.name for recipe in used_by)
        raise ReferencedError(
            f"食材「{ingredient.name}」正被 {len(used_by)} 道菜使用，不能删除",
            hint=f"请先修改或删除这些菜谱：{names}",
            context={
                "ingredientId": ingredient_id,
                "recipes": [recipe.id for recipe in used_by],
            },
        )

    session.delete(ingredient)
