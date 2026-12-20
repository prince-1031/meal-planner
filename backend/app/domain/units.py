"""单位体系：维度、换算系数、基准单位。

设计要点（见《02-系统分析》2.9）：单位是**数据**不是行为，
所以不做 Gram/Kilogram 这样的子类，而是一张表 + 维度 + 系数。
新增单位只需要加一行。
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from app.domain.errors import UnknownUnitError


class Dimension(str, Enum):
    """维度相同才允许换算与相加。"""

    WEIGHT = "weight"
    VOLUME = "volume"
    COUNT = "count"


@dataclass(frozen=True, slots=True)
class Unit:
    id: str
    symbol: str
    dimension: Dimension
    factor: Decimal  # 换算到基准单位的系数

    def to_base(self, amount: Decimal) -> Decimal:
        return amount * self.factor


UNITS: dict[str, Unit] = {
    unit.id: unit
    for unit in (
        Unit("g", "g", Dimension.WEIGHT, Decimal("1")),
        Unit("kg", "kg", Dimension.WEIGHT, Decimal("1000")),
        Unit("ml", "ml", Dimension.VOLUME, Decimal("1")),
        Unit("l", "L", Dimension.VOLUME, Decimal("1000")),
        Unit("piece", "个", Dimension.COUNT, Decimal("1")),
        Unit("root", "根", Dimension.COUNT, Decimal("1")),
        Unit("bunch", "把", Dimension.COUNT, Decimal("1")),
        Unit("clove", "瓣", Dimension.COUNT, Decimal("1")),
        Unit("slice", "片", Dimension.COUNT, Decimal("1")),
        Unit("tbsp", "汤勺", Dimension.COUNT, Decimal("1")),
        Unit("tsp", "茶勺", Dimension.COUNT, Decimal("1")),
    )
}

# 重量与容量有统一基准；计数单位各算各的，不互相换算。
BASE_UNIT: dict[Dimension, str] = {
    Dimension.WEIGHT: "g",
    Dimension.VOLUME: "ml",
}


def get_unit(unit_id: str) -> Unit:
    """按 id 取单位；不存在时抛出带可用列表的错误。"""
    key = (unit_id or "").strip().lower()
    unit = UNITS.get(key)
    if unit is None:
        available = "、".join(u.id for u in UNITS.values())
        raise UnknownUnitError(
            f"未知单位「{unit_id}」",
            hint=f"可用单位：{available}",
            context={"unitId": unit_id},
        )
    return unit
