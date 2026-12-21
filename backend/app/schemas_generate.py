"""菜单生成与采用的出入参。"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field

from app.schemas import CamelModel


class GenerateIn(CamelModel):
    start_date: date
    days: int = Field(default=7, ge=1, le=14)
    budget: Decimal | None = Field(default=None, gt=0, allow_inf_nan=False)
    seed: int | None = None
    attempts: int = Field(default=300, ge=10, le=2000)
    candidates: int = Field(default=3, ge=1, le=5)


class CandidateMealOut(CamelModel):
    date: date
    slot: str
    recipe_id: str
    side_ids: list[str] = Field(default_factory=list)


class FactorOut(CamelModel):
    key: str
    label: str
    weight: float
    score: int | None


class PriceGapOut(CamelModel):
    name: str
    reason: str


class CostOut(CamelModel):
    subtotal: Decimal
    budget: Decimal | None
    status: Literal["unset", "within", "over", "unknown"]
    gaps: list[PriceGapOut]


class CandidateOut(CamelModel):
    factors: list[FactorOut]
    cost: CostOut
    score: int
    violations: list[str]
    meals: list[CandidateMealOut]


class GenerateOut(CamelModel):
    seed: int
    candidates: list[CandidateOut]


class ApplyMealIn(CamelModel):
    date: date
    slot: Literal["lunch", "dinner"]
    recipe_id: str
    side_ids: list[str] = Field(default_factory=list)


class ApplyIn(CamelModel):
    start_date: date
    days: int = Field(default=7, ge=1, le=14)
    meals: list[ApplyMealIn] = Field(min_length=1)
