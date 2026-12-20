"""领域实体：纯 Python 数据类，不依赖 SQLAlchemy。

服务层负责把 ORM 行映射成这里的对象，算法只认这里的类型，
因此约束、生成器、汇总器都能在没有数据库的情况下被测试。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.domain.quantity import Quantity


@dataclass(frozen=True, slots=True)
class Ingredient:
    id: str
    name: str
    zone: str
    default_unit: str
    price: Decimal | None = None


@dataclass(frozen=True, slots=True)
class RecipeItem:
    ingredient_id: str
    quantity: Quantity


@dataclass(frozen=True, slots=True)
class Recipe:
    id: str
    name: str
    category: str
    minutes: int
    items: tuple[RecipeItem, ...] = ()
    tags: tuple[str, ...] = ()

    def contains(self, ingredient_id: str) -> bool:
        return any(item.ingredient_id == ingredient_id for item in self.items)

    def ingredient_ids(self) -> set[str]:
        return {item.ingredient_id for item in self.items}


@dataclass(frozen=True, slots=True)
class Member:
    id: str
    name: str
    avoid_ids: frozenset[str] = frozenset()

    def avoids(self, ingredient_id: str) -> bool:
        return ingredient_id in self.avoid_ids


@dataclass(frozen=True, slots=True)
class Meal:
    date: date
    slot: str
    recipe_id: str | None = None
    locked: bool = False
    side_ids: tuple[str, ...] = ()

    def key(self) -> str:
        return f"{self.date.isoformat()}:{self.slot}"

    def dish_ids(self) -> tuple[str, ...]:
        """一餐的全部菜：主菜在前，配菜按顺序跟在后面。"""
        return ((self.recipe_id,) if self.recipe_id else ()) + self.side_ids


@dataclass(frozen=True, slots=True)
class WeeklyMenu:
    id: str
    start_date: date
    meals: tuple[Meal, ...] = ()
    state: str = "draft"

    def recipe_ids(self) -> list[str]:
        return [
            recipe_id
            for meal in self.meals
            for recipe_id in meal.dish_ids()
        ]

    def contains_avoided(self, avoid_ids: set[str]) -> bool:
        """返回菜单里是否出现了被忌口的菜谱。调用方需先把食材映射进菜谱。"""
        return any(recipe_id in avoid_ids for recipe_id in self.recipe_ids())


@dataclass(frozen=True, slots=True)
class ShoppingItem:
    ingredient_id: str
    name: str
    zone: str
    amount: Decimal
    unit_id: str
    sources: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ShoppingList:
    id: str
    menu_id: str
    items: tuple[ShoppingItem, ...] = ()
    state: str = "valid"
    generated_at: str | None = None


@dataclass(frozen=True, slots=True)
class MenuPlan:
    id: str
    name: str
    snapshot: dict = field(default_factory=dict)
    saved_at: str | None = None
