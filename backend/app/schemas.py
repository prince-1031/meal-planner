"""接口出入参模型。

字段用 camelCase 与前端对齐；数量与金额一律用字符串传输，
避免 JSON 的数字精度问题。
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def to_camel(name: str) -> str:
    head, *rest = name.split("_")
    return head + "".join(part.capitalize() for part in rest)


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


Zone = Literal["蔬菜", "肉蛋", "水产", "主食", "调料", "其他"]
Category = Literal["家常", "荤菜", "素菜", "汤", "主食"]


class IngredientIn(CamelModel):
    name: str = Field(min_length=1, max_length=40)
    zone: Zone
    default_unit: str = Field(min_length=1, max_length=16)
    price: str | None = None

    @field_validator("price")
    @classmethod
    def _price_decimal(cls, value: str | None) -> str | None:
        if value in (None, ""):
            return None
        try:
            if Decimal(value) < 0:
                raise ValueError("单价不能为负")
        except InvalidOperation as exc:  # pragma: no cover - 防御性
            raise ValueError("单价格式不正确") from exc
        return value


class IngredientOut(CamelModel):
    id: str
    name: str
    zone: str
    default_unit: str
    price: Decimal | None = None


class RecipeItemIn(CamelModel):
    ingredient_id: str
    amount: str | None = None
    unit: str | None = None
    hint: str | None = None


class RecipeItemOut(CamelModel):
    ingredient_id: str
    amount: Decimal | None = None
    unit: str | None = None
    hint: str | None = None
    text: str


class RecipeIn(CamelModel):
    name: str = Field(min_length=1, max_length=60)
    category: Category
    minutes: int = Field(gt=0, le=600)
    tags: list[str] = Field(default_factory=list)
    steps: str = ""
    items: list[RecipeItemIn] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def _unique_ingredients(cls, items: list[RecipeItemIn]) -> list[RecipeItemIn]:
        ids = [item.ingredient_id for item in items]
        if len(ids) != len(set(ids)):
            raise ValueError("同一种食材只能出现一次")
        return items


class RecipeOut(CamelModel):
    id: str
    name: str
    category: str
    minutes: int
    tags: list[str]
    steps: str
    image_url: str | None = None
    items: list[RecipeItemOut]
