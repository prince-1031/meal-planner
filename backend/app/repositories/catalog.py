"""菜谱与食材的查询。

只做“怎么取”，不做业务判断；校验与错误提示放在 services。
"""

from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.engine import Result
from sqlalchemy.orm import Session

from app.models import Ingredient, Recipe, RecipeItem


def list_ingredients(session: Session, zone: str | None = None) -> list[Ingredient]:
    stmt = select(Ingredient).order_by(Ingredient.zone, Ingredient.name)
    if zone:
        stmt = stmt.where(Ingredient.zone == zone)
    return list(session.scalars(stmt).all())


def get_ingredient(session: Session, ingredient_id: str) -> Ingredient | None:
    return session.get(Ingredient, ingredient_id)


def find_ingredient_by_name(session: Session, name: str) -> Ingredient | None:
    return session.scalar(select(Ingredient).where(Ingredient.name == name))


def add_ingredient(session: Session, ingredient: Ingredient) -> Ingredient:
    session.add(ingredient)
    session.flush()
    return ingredient


def recipes_using(session: Session, ingredient_id: str) -> list[Recipe]:
    stmt = (
        select(Recipe)
        .join(RecipeItem, RecipeItem.recipe_id == Recipe.id)
        .where(RecipeItem.ingredient_id == ingredient_id)
        .order_by(Recipe.name)
    )
    return list(session.scalars(stmt).all())


def list_recipes(
    session: Session,
    keyword: str | None = None,
    category: str | None = None,
    max_minutes: int | None = None,
) -> list[Recipe]:
    stmt = select(Recipe).order_by(Recipe.minutes, Recipe.name)

    if category:
        stmt = stmt.where(Recipe.category == category)
    if max_minutes is not None:
        stmt = stmt.where(Recipe.minutes <= max_minutes)
    if keyword:
        like = f"%{keyword}%"
        stmt = (
            stmt.outerjoin(RecipeItem, RecipeItem.recipe_id == Recipe.id)
            .outerjoin(Ingredient, Ingredient.id == RecipeItem.ingredient_id)
            .where(or_(Recipe.name.like(like), Ingredient.name.like(like)))
            .distinct()
        )

    return list(session.scalars(stmt).unique().all())


def get_recipe(session: Session, recipe_id: str) -> Recipe | None:
    return session.get(Recipe, recipe_id)


def find_recipe_by_name(session: Session, name: str) -> Recipe | None:
    return session.scalar(select(Recipe).where(Recipe.name == name))


def recipe_ingredient_rows(session: Session) -> Result[str, str, str, str | None]:
    """查询问答用的菜名、分类和配料名。"""
    return session.execute(
        select(Recipe.id, Recipe.name, Recipe.category, Ingredient.name)
        .outerjoin(RecipeItem, RecipeItem.recipe_id == Recipe.id)
        .outerjoin(Ingredient, Ingredient.id == RecipeItem.ingredient_id)
        .order_by(Recipe.minutes, Recipe.id, RecipeItem.position)
    )
