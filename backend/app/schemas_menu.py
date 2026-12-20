"""成员接口与菜单接口的出入参。"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import Field

from app.schemas import CamelModel


class MemberIn(CamelModel):
    name: str = Field(min_length=1, max_length=40)
    avoid_ids: list[str] = Field(default_factory=list)


class MemberOut(CamelModel):
    id: str
    name: str
    avoid_ids: list[str]


class MealOut(CamelModel):
    date: date
    slot: str
    recipe_id: str | None = None
    side_ids: list[str] = Field(default_factory=list)
    locked: bool = False


class MenuOut(CamelModel):
    id: str
    start_date: date
    state: str
    meals: list[MealOut]


class MenuCreateIn(CamelModel):
    start_date: date
    days: int = Field(default=7, ge=1, le=14)


class ReplaceIn(CamelModel):
    date: date
    slot: Literal["lunch", "dinner"]
    recipe_id: str


class LockIn(CamelModel):
    date: date
    slot: Literal["lunch", "dinner"]
    locked: bool


class DishIn(CamelModel):
    date: date
    slot: Literal["lunch", "dinner"]
    recipe_id: str
