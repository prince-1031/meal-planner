"""采购清单汇总：把 14 餐的用料合并成一张购物清单。

规则见《02》2.10.2：
- 先剔除提示量；
- 按“食材 + 维度”分桶（计数按具体单位分桶，避免“个”和“根”被合并）；
- 桶内换算到基准单位求和；
- 重量/容量 ≥1000 进位到 kg/L；
- 最终数量四舍五入为整数；
- 按超市分区与名称排序。
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.domain.entities import Ingredient, Recipe, WeeklyMenu
from app.domain.units import Dimension

ZONE_ORDER = ("蔬菜", "肉蛋", "水产", "主食", "调料", "其他")


@dataclass(frozen=True, slots=True)
class AggregatedItem:
    ingredient_id: str
    name: str
    zone: str
    amount: Decimal
    unit_id: str
    sources: tuple[str, ...]


def round_amount(amount: Decimal) -> Decimal:
    return amount.to_integral_value(rounding=ROUND_HALF_UP)


def _display(base: Decimal, dimension: Dimension, unit_id: str) -> tuple[Decimal, str]:
    if dimension is Dimension.WEIGHT:
        return (round_amount(base / 1000), "kg") if base >= 1000 else (round_amount(base), "g")
    if dimension is Dimension.VOLUME:
        return (round_amount(base / 1000), "l") if base >= 1000 else (round_amount(base), "ml")
    return round_amount(base), unit_id


def build(
    menu: WeeklyMenu,
    recipes: dict[str, Recipe],
    ingredients: dict[str, Ingredient],
    servings: Decimal = Decimal("1"),
) -> list[AggregatedItem]:
    buckets: dict[tuple[str, str], dict] = {}

    for meal in menu.meals:
        for recipe_id in meal.dish_ids():
            recipe = recipes.get(recipe_id)
            if recipe is None:
                continue

            for item in recipe.items:
                quantity = item.quantity
                if quantity.is_hint():
                    continue

                ingredient = ingredients.get(item.ingredient_id)
                if ingredient is None:
                    continue

                dimension = quantity.dimension
                key = (
                    (ingredient.id, quantity.unit_id or "")
                    if dimension is Dimension.COUNT
                    else (ingredient.id, dimension.value)
                )

                bucket = buckets.get(key)
                if bucket is None:
                    bucket = {
                        "ingredient": ingredient,
                        "dimension": dimension,
                        "base": Decimal("0"),
                        "unit_id": quantity.unit_id or "",
                        "sources": [],
                    }
                    buckets[key] = bucket

                base = quantity.to_base() * servings
                # 先合并精确用量，最终展示时再取整，避免每道菜分别取整多买。
                bucket["base"] += base
                if recipe.name not in bucket["sources"]:
                    bucket["sources"].append(recipe.name)

    items: list[AggregatedItem] = []
    for bucket in buckets.values():
        amount, unit_id = _display(bucket["base"], bucket["dimension"], bucket["unit_id"])
        ingredient: Ingredient = bucket["ingredient"]
        items.append(
            AggregatedItem(
                ingredient_id=ingredient.id,
                name=ingredient.name,
                zone=ingredient.zone,
                amount=amount,
                unit_id=unit_id,
                sources=tuple(sorted(bucket["sources"])),
            )
        )

    items.sort(
        key=lambda item: (
            ZONE_ORDER.index(item.zone) if item.zone in ZONE_ORDER else len(ZONE_ORDER),
            item.name,
        )
    )
    return items
