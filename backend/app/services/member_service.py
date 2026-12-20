"""成员用例：新增、更新、删除，忌口必须是已有食材。"""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy.orm import Session

from app.domain.errors import DuplicateError, NotFoundError
from app.models import Member, MemberAvoid
from app.repositories import catalog, members
from app.schemas_menu import MemberIn


def list_all(session: Session) -> list[Member]:
    return members.list_members(session)


def _check_avoids(session: Session, avoid_ids: list[str]) -> None:
    for ingredient_id in avoid_ids:
        if catalog.get_ingredient(session, ingredient_id) is None:
            raise NotFoundError(
                f"忌口食材不存在：{ingredient_id}",
                hint="请先在食材库中新增该食材",
                context={"ingredientId": ingredient_id},
            )


def create(session: Session, payload: MemberIn) -> Member:
    if members.find_member_by_name(session, payload.name) is not None:
        raise DuplicateError(
            f"成员「{payload.name}」已存在",
            hint="换一个名字，或直接编辑已有成员",
            context={"name": payload.name},
        )
    _check_avoids(session, payload.avoid_ids)

    member = Member(id=f"m_{uuid4().hex[:10]}", name=payload.name)
    for ingredient_id in dict.fromkeys(payload.avoid_ids):
        member.avoids.append(MemberAvoid(ingredient_id=ingredient_id))
    session.add(member)
    session.flush()
    return member


def update(session: Session, member_id: str, payload: MemberIn) -> Member:
    member = members.get_member(session, member_id)
    if member is None:
        raise NotFoundError(
            "成员不存在",
            hint="刷新页面后再试",
            context={"memberId": member_id},
        )

    existing = members.find_member_by_name(session, payload.name)
    if existing is not None and existing.id != member_id:
        raise DuplicateError(
            f"成员「{payload.name}」已存在",
            hint="换一个名字",
            context={"name": payload.name},
        )
    _check_avoids(session, payload.avoid_ids)

    member.name = payload.name
    member.avoids.clear()
    for ingredient_id in dict.fromkeys(payload.avoid_ids):
        member.avoids.append(MemberAvoid(ingredient_id=ingredient_id))
    session.flush()
    return member


def remove(session: Session, member_id: str) -> None:
    member = members.get_member(session, member_id)
    if member is None:
        raise NotFoundError(
            "成员不存在",
            hint="刷新页面后再试",
            context={"memberId": member_id},
        )
    session.delete(member)


def to_out(member: Member) -> dict:
    return {
        "id": member.id,
        "name": member.name,
        "avoidIds": [row.ingredient_id for row in member.avoids],
    }
