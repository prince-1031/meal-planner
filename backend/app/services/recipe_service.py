"""菜谱用例：新增、查询、更新、删除。"""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.errors import DuplicateError, NotFoundError, StateError, ValidationError
from app.domain.quantity import Quantity
from app.models import Meal, MealSide, Recipe, RecipeItem
from app.repositories import catalog
from app.schemas import RecipeIn, RecipeItemIn, RecipeItemOut, RecipeOut


def _quantity_of(item: RecipeItemIn) -> Quantity:
    if item.hint:
        return Quantity.hint_of(item.hint)
    if item.amount is None or not item.unit:
        raise ValidationError(
            "用量缺少数量或单位",
            hint="请填写数量并选择单位，或者标记为「适量」",
            context={"ingredientId": item.ingredient_id},
        )
    return Quantity.of(item.amount, item.unit)


def _build_items(session: Session, payload: RecipeIn) -> list[tuple[str, Quantity]]:
    pairs: list[tuple[str, Quantity]] = []
    for item in payload.items:
        ingredient = catalog.get_ingredient(session, item.ingredient_id)
        if ingredient is None:
            raise NotFoundError(
                f"食材不存在：{item.ingredient_id}",
                hint="请先在食材库中新增该食材",
                context={"ingredientId": item.ingredient_id},
            )
        pairs.append((ingredient.id, _quantity_of(item)))
    return pairs


def _apply(recipe: Recipe, payload: RecipeIn, pairs: list[tuple[str, Quantity]]) -> None:
    recipe.name = payload.name
    recipe.category = payload.category
    recipe.minutes = payload.minutes
    recipe.tags = list(payload.tags)
    recipe.steps = payload.steps

    recipe.items.clear()
    for position, (ingredient_id, quantity) in enumerate(pairs):
        recipe.items.append(
            RecipeItem(
                ingredient_id=ingredient_id,
                amount=quantity.amount,
                unit=quantity.unit_id,
                hint=quantity.hint,
                position=position,
            )
        )


def list_all(
    session: Session,
    keyword: str | None = None,
    category: str | None = None,
    max_minutes: int | None = None,
) -> list[Recipe]:
    return catalog.list_recipes(session, keyword, category, max_minutes)


def create(session: Session, payload: RecipeIn) -> Recipe:
    if catalog.find_recipe_by_name(session, payload.name) is not None:
        raise DuplicateError(
            f"菜谱「{payload.name}」已存在",
            hint="换一个名字，或编辑已有菜谱",
            context={"name": payload.name},
        )

    pairs = _build_items(session, payload)
    recipe = Recipe(
        id=f"r_{uuid4().hex[:10]}",
        name=payload.name,
        category=payload.category,
        minutes=payload.minutes,
        tags=[],
        steps="",
    )
    _apply(recipe, payload, pairs)
    session.add(recipe)
    session.flush()
    return recipe


def update(session: Session, recipe_id: str, payload: RecipeIn) -> Recipe:
    recipe = catalog.get_recipe(session, recipe_id)
    if recipe is None:
        raise NotFoundError(
            "菜谱不存在",
            hint="刷新页面后再试",
            context={"recipeId": recipe_id},
        )

    existing = catalog.find_recipe_by_name(session, payload.name)
    if existing is not None and existing.id != recipe_id:
        raise DuplicateError(
            f"菜谱「{payload.name}」已存在",
            hint="换一个名字",
            context={"name": payload.name},
        )

    pairs = _build_items(session, payload)
    _apply(recipe, payload, pairs)
    session.flush()
    return recipe


def remove(session: Session, recipe_id: str) -> None:
    recipe = catalog.get_recipe(session, recipe_id)
    if recipe is None:
        raise NotFoundError(
            "菜谱不存在",
            hint="刷新页面后再试",
            context={"recipeId": recipe_id},
        )
    used_main = session.scalar(
        select(Meal.id).where(Meal.recipe_id == recipe_id).limit(1)
    )
    used_side = session.scalar(
        select(MealSide.id).where(MealSide.recipe_id == recipe_id).limit(1)
    )
    if used_main is not None or used_side is not None:
        raise StateError(
            "这道菜正在菜单里使用，不能删除",
            hint="先到菜单页换掉这道菜，再删除",
            context={"recipeId": recipe_id},
        )

    session.delete(recipe)


def set_image(session: Session, recipe_id: str, image_url: str) -> Recipe:
    recipe = catalog.get_recipe(session, recipe_id)
    if recipe is None:
        raise NotFoundError(
            "菜谱不存在",
            hint="刷新页面后再试",
            context={"recipeId": recipe_id},
        )
    recipe.image_url = image_url
    session.flush()
    return recipe


def to_out(recipe: Recipe) -> RecipeOut:
    """ORM -> 接口模型；text 字段直接把用量渲染成「1.5 kg」「适量」。"""
    items: list[RecipeItemOut] = []
    for item in recipe.items:
        quantity = (
            Quantity.hint_of(item.hint)
            if item.hint
            else Quantity(item.amount, item.unit, None)
        )
        items.append(
            RecipeItemOut(
                ingredient_id=item.ingredient_id,
                amount=item.amount,
                unit=item.unit,
                hint=item.hint,
                text=quantity.format(),
            )
        )

    return RecipeOut(
        id=recipe.id,
        name=recipe.name,
        category=recipe.category,
        minutes=recipe.minutes,
        tags=list(recipe.tags or []),
        steps=recipe.steps or "",
        image_url=recipe.image_url,
        items=items,
    )
