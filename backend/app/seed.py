"""示例数据装载。

首次启动时写入 100 道菜、62 种食材、3 名成员；重置时先清空再重建。
数据放在 seed/*.json，与代码分离——改内容不用改逻辑。
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import (
    Ingredient,
    Meal,
    Member,
    MemberAvoid,
    Menu,
    Plan,
    Recipe,
    RecipeItem,
    Setting,
    ShoppingItem,
    ShoppingList,
)

SEED_DIR = Path(__file__).parent / "seed"


def _load(name: str) -> dict[str, Any]:
    return json.loads((SEED_DIR / name).read_text(encoding="utf-8"))


def _to_decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    return Decimal(str(value))


def seed_if_empty(session: Session) -> bool:
    """库里没有菜谱时写入示例数据；已有数据则不动。"""
    if session.scalar(select(Recipe.id).limit(1)) is not None:
        return False
    load_seed(session)
    return True


def initialize_data(session: Session) -> None:
    """空库填入示例，已有数据库仅补齐历史版本缺少的默认值。"""
    seed_if_empty(session)
    sync_seed_images(session)
    setting = session.get(Setting, 1)
    if setting is None:
        return
    payload = dict(setting.payload or {})
    if "people" not in payload or "baseServings" not in payload:
        payload.setdefault("people", 2)
        payload.setdefault("baseServings", 2)
        setting.payload = payload


def sync_seed_images(session: Session) -> int:
    """给旧库里的示例菜谱补封面图。

    只填空值，不覆盖用户自己上传的照片（上传的地址带 ?v= 时间戳）。
    返回补了多少条。
    """
    updated = 0
    for row in _load("recipes.json")["items"]:
        image_url = row.get("imageUrl")
        if not image_url:
            continue
        recipe = session.get(Recipe, row["id"])
        if recipe is None or recipe.image_url:
            continue
        recipe.image_url = image_url
        updated += 1
    return updated


def load_seed(session: Session) -> None:
    """写入（或补充）示例数据。调用方负责提交。"""
    for row in _load("ingredients.json")["items"]:
        session.merge(
            Ingredient(
                id=row["id"],
                name=row["name"],
                zone=row["zone"],
                default_unit=row["defaultUnit"],
                price=_to_decimal(row.get("price")),
            )
        )

    for row in _load("recipes.json")["items"]:
        recipe = session.get(Recipe, row["id"])
        if recipe is None:
            recipe = Recipe(id=row["id"])
            session.add(recipe)
        recipe.name = row["name"]
        recipe.category = row["category"]
        recipe.minutes = row["minutes"]
        recipe.tags = row.get("tags", [])
        recipe.steps = row.get("steps", "")
        if row.get("imageUrl"):
            recipe.image_url = row["imageUrl"]
        recipe.items.clear()
        for position, item in enumerate(row["items"]):
            recipe.items.append(
                RecipeItem(
                    ingredient_id=item["ingredientId"],
                    amount=_to_decimal(item.get("amount")),
                    unit=item.get("unit"),
                    hint=item.get("hint"),
                    position=position,
                )
            )

    for row in _load("members.json")["items"]:
        member = session.get(Member, row["id"])
        if member is None:
            member = Member(id=row["id"])
            session.add(member)
        member.name = row["name"]
        member.avoids.clear()
        for ingredient_id in row.get("avoid", []):
            member.avoids.append(MemberAvoid(ingredient_id=ingredient_id))

    settings_row = session.get(Setting, 1)
    payload = _load("settings.json")
    if settings_row is None:
        session.add(Setting(id=1, payload=payload))
    else:
        settings_row.payload = payload


def reset_data(session: Session) -> None:
    """清空业务数据后重建示例数据。"""
    for model in (ShoppingItem, ShoppingList, Meal, Menu, Plan):
        session.execute(delete(model))
    for model in (RecipeItem, Recipe, MemberAvoid, Member, Ingredient, Setting):
        session.execute(delete(model))
    session.flush()
    load_seed(session)
