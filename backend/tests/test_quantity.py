"""T03 验收：单位换算、数量两态、相加与格式化。"""

from __future__ import annotations

from decimal import Decimal

import pytest

from app.domain.errors import (
    HintNotComputableError,
    UnitMismatchError,
    UnknownUnitError,
    ValidationError,
)
from app.domain.quantity import Quantity


def test_weight_converts_to_base() -> None:
    assert Quantity.of(500, "g").to_base() == Decimal("500")
    assert Quantity.of(1, "kg").to_base() == Decimal("1000")
    assert Quantity.of("0.5", "kg").to_base() == Decimal("500")


def test_volume_converts_to_base() -> None:
    assert Quantity.of(250, "ml").to_base() == Decimal("250")
    assert Quantity.of(2, "l").to_base() == Decimal("2000")


def test_same_dimension_adds_in_base_unit() -> None:
    total = Quantity.of(500, "g").add(Quantity.of(1, "kg"))

    assert total.amount == Decimal("1500")
    assert total.unit_id == "g"
    assert total.format() == "1.5 kg"


def test_cross_dimension_add_raises() -> None:
    with pytest.raises(UnitMismatchError):
        Quantity.of(500, "g").add(Quantity.of(250, "ml"))


def test_different_count_units_cannot_add() -> None:
    with pytest.raises(UnitMismatchError):
        Quantity.of(2, "piece").add(Quantity.of(1, "root"))


def test_hint_cannot_convert() -> None:
    with pytest.raises(HintNotComputableError):
        Quantity.hint_of("适量").to_base()


def test_hint_cannot_add() -> None:
    with pytest.raises(HintNotComputableError):
        Quantity.hint_of("适量").add(Quantity.of(1, "g"))


def test_zero_amount_rejected() -> None:
    with pytest.raises(ValidationError):
        Quantity.of(0, "g")


def test_negative_amount_rejected() -> None:
    with pytest.raises(ValidationError):
        Quantity.of(-3, "piece")


def test_missing_unit_rejected() -> None:
    with pytest.raises(ValidationError):
        Quantity(Decimal("3"), None, None)


def test_hint_and_amount_are_mutually_exclusive() -> None:
    with pytest.raises(ValidationError):
        Quantity(Decimal("3"), "piece", "适量")


def test_unknown_unit_rejected() -> None:
    with pytest.raises(UnknownUnitError):
        Quantity.of(1, "英里")


def test_unit_id_is_case_insensitive() -> None:
    quantity = Quantity.of(1, "KG")

    assert quantity.unit_id == "kg"
    assert quantity.format() == "1 kg"


def test_format_weight_below_threshold() -> None:
    assert Quantity.of(500, "g").format() == "500 g"


def test_format_weight_promotes_to_kg() -> None:
    assert Quantity.of(1500, "g").format() == "1.5 kg"


def test_format_volume_promotes_to_litre() -> None:
    assert Quantity.of(1500, "ml").format() == "1.5 L"


def test_format_count_keeps_integer() -> None:
    assert Quantity.of(3, "piece").format() == "3 个"


def test_format_fractional_count_rounds_up_with_mark() -> None:
    assert Quantity.of("0.5", "piece").format() == "约 1 个"


def test_format_hint_returns_original_text() -> None:
    assert Quantity.hint_of("适量").format() == "适量"
