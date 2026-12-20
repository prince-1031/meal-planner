"""方案与设置的出入参。"""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas import CamelModel


class PlanIn(CamelModel):
    name: str = Field(min_length=1, max_length=40)


class PlanOut(CamelModel):
    id: str
    name: str
    saved_at: datetime
