"""数量值对象。

两种合法形态，互斥：
- 有数值：`Quantity.of(3, "piece")`、`Quantity.of("500", "g")`
- 提示量：`Quantity.hint_of("适量")`

这么设计是为了让“适量”成为**一种合法的值**，而不是 null——
否则汇总、加总、格式化各处都要判空，漏一处就是运行时错误。
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_CEILING, Decimal

from app.domain.errors import (
    HintNotComputableError,
    UnitMismatchError,
    ValidationError,
)
from app.domain.units import BASE_UNIT, Dimension, Unit, get_unit


def _trim(value: Decimal) -> str:
    """去掉多余的小数位与尾零，例如 1.50 -> 1.5、500 -> 500。"""
    text = format(value.normalize(), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


@dataclass(frozen=True, slots=True)
class Quantity:
    amount: Decimal | None = None
    unit_id: str | None = None
    hint: str | None = None

    def __post_init__(self) -> None:
        has_amount = self.amount is not None
        has_hint = bool(self.hint)

        if has_amount == has_hint:
            raise ValidationError(
                "用量必须是有数值的量，或者提示量，二者只能有一个",
                hint="例如「3 个」或「适量」",
            )

        if has_amount:
            if self.amount <= 0:
                raise ValidationError(
                    "用量必须大于 0",
                    hint="请填写正数，或改成「适量」",
                    context={"amount": str(self.amount)},
                )
            if not self.unit_id:
                raise ValidationError("用量缺少单位", hint="请选择 g、个、汤勺 等")
            unit = get_unit(self.unit_id)
            object.__setattr__(self, "unit_id", unit.id)

    # ---------- 构造 ----------

    @classmethod
    def of(cls, amount: Decimal | str | int | float, unit_id: str) -> "Quantity":
        return cls(Decimal(str(amount)), unit_id, None)

    @classmethod
    def hint_of(cls, text: str) -> "Quantity":
        return cls(None, None, text)

    # ---------- 查询 ----------

    def is_hint(self) -> bool:
        return self.hint is not None

    @property
    def unit(self) -> Unit:
        if self.unit_id is None:
            raise HintNotComputableError(
                "提示量没有单位",
                hint="「适量」只在菜谱里显示，不参与换算",
            )
        return get_unit(self.unit_id)

    @property
    def dimension(self) -> Dimension:
        return self.unit.dimension

    # ---------- 运算 ----------

    def to_base(self) -> Decimal:
        """换算到基准单位（重量 g、容量 ml、计数为自身）。"""
        if self.is_hint():
            raise HintNotComputableError(
                "提示量不参与计算",
                hint="「适量」只在菜谱里显示，不进采购清单",
            )
        assert self.amount is not None
        return self.unit.to_base(self.amount)

    def add(self, other: "Quantity") -> "Quantity":
        """同维度相加，返回基准单位的新值对象。"""
        if self.is_hint() or other.is_hint():
            raise HintNotComputableError(
                "提示量不能相加",
                hint="请把「适量」改成具体数量后再合并",
            )
        if self.unit.dimension is not other.unit.dimension:
            raise UnitMismatchError(
                f"「{self.unit.symbol}」和「{other.unit.symbol}」不是同一维度，不能相加",
                hint="重量、容量、计数三类之间不换算",
            )
        if self.unit.dimension is Dimension.COUNT and self.unit_id != other.unit_id:
            raise UnitMismatchError(
                f"「{self.unit.symbol}」和「{other.unit.symbol}」是不同计数单位，不能相加",
                hint="计数单位之间不换算，请统一单位后再合并",
            )

        total = self.to_base() + other.to_base()
        base_unit = BASE_UNIT.get(self.unit.dimension)
        if base_unit is not None:
            return Quantity(total, base_unit, None)
        return Quantity(total, self.unit_id, None)

    # ---------- 展示 ----------

    def format(self) -> str:
        if self.is_hint():
            return self.hint or ""
        assert self.amount is not None
        unit = self.unit

        if unit.dimension is Dimension.COUNT:
            whole = self.amount.to_integral_value(rounding=ROUND_CEILING)
            if whole == self.amount:
                return f"{int(whole)} {unit.symbol}"
            return f"约 {int(whole)} {unit.symbol}"

        base = self.to_base()
        if base >= 1000:
            big = get_unit("kg" if unit.dimension is Dimension.WEIGHT else "l")
            value = (base / 1000).quantize(Decimal("0.1"))
            return f"{_trim(value)} {big.symbol}"

        return f"{_trim(self.amount)} {unit.symbol}"

    def __str__(self) -> str:  # pragma: no cover - 便于调试
        return self.format()
