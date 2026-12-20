"""采购清单的出入参。"""

from __future__ import annotations

from decimal import Decimal

from app.schemas import CamelModel


class ShoppingItemOut(CamelModel):
    ingredient_id: str
    name: str
    zone: str
    amount: Decimal
    unit: str
    sources: list[str]


class ShoppingListOut(CamelModel):
    id: str
    menu_id: str
    state: str
    items: list[ShoppingItemOut]
