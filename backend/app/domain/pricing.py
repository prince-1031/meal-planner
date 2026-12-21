"""Estimate ingredient consumption, preserving gaps instead of pricing them at zero."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal

from app.domain.constraints.base import CheckContext
from app.domain.entities import Recipe, WeeklyMenu
from app.domain.units import Dimension, get_unit


@dataclass(frozen=True, slots=True)
class PriceGap:
    name: str
    reason: Literal["missing_price", "unknown_amount", "unit_mismatch", "missing_recipe"]


@dataclass(frozen=True, slots=True)
class Estimate:
    subtotal: Decimal
    gaps: tuple[PriceGap, ...]


def quote_recipe(recipe: Recipe, context: CheckContext) -> Estimate:
    subtotal = Decimal(0)
    gaps: list[PriceGap] = []
    if not recipe.items:
        gaps.append(PriceGap(recipe.name, "unknown_amount"))
    for item in recipe.items:
        quantity = item.quantity
        ingredient = context.ingredients.get(item.ingredient_id)
        name = ingredient.name if ingredient else item.ingredient_id
        if quantity.is_hint():
            gaps.append(PriceGap(name, "unknown_amount"))
        elif ingredient is None or ingredient.price is None:
            gaps.append(PriceGap(name, "missing_price"))
        else:
            unit = get_unit(ingredient.default_unit)
            if quantity.dimension != unit.dimension or (
                unit.dimension == Dimension.COUNT and quantity.unit_id != unit.id
            ):
                gaps.append(PriceGap(name, "unit_mismatch"))
                continue
            subtotal += quantity.to_base() / unit.factor * ingredient.price
    return Estimate(subtotal * context.serving_ratio, tuple(gaps))


class PriceBook:
    """One generation request can sample a recipe hundreds of times."""

    def __init__(self, context: CheckContext):
        self.quotes = {rid: quote_recipe(r, context) for rid, r in context.recipes.items()}

    def estimate(self, menu: WeeklyMenu) -> Estimate:
        subtotal = Decimal(0)
        gaps: dict[PriceGap, None] = {}
        for rid in menu.recipe_ids():
            quote = self.quotes.get(rid)
            if quote is None:
                gaps[PriceGap(rid, "missing_recipe")] = None
                continue
            subtotal += quote.subtotal
            for gap in quote.gaps:
                gaps[gap] = None
        # Round once, after combining small quantities from all dishes.
        return Estimate(subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), tuple(gaps))
