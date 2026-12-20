"""成员的查询。"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Member


def list_members(session: Session) -> list[Member]:
    return list(session.scalars(select(Member).order_by(Member.name)).all())


def get_member(session: Session, member_id: str) -> Member | None:
    return session.get(Member, member_id)


def find_member_by_name(session: Session, name: str) -> Member | None:
    return session.scalar(select(Member).where(Member.name == name))
