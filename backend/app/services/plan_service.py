"""方案：把当前菜单存成快照，之后可以整体恢复。"""

from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.errors import NotFoundError
from app.models import MealSide, Menu, Plan
from app.schemas_menu import MenuCreateIn
from app.schemas_plan import PlanIn, PlanOut
from app.services import menu_service


def list_all(session: Session) -> list[Plan]:
    return list(session.scalars(select(Plan).order_by(Plan.saved_at.desc())).all())


def _snapshot(menu: Menu) -> dict:
    return {
        "startDate": menu.start_date.isoformat(),
        "days": menu.days,
        "state": "draft",
        "meals": [
            {
                "date": meal.date.isoformat(),
                "slot": meal.slot,
                "recipeId": meal.recipe_id,
                "sideIds": [side.recipe_id for side in meal.sides],
                "locked": meal.locked,
            }
            for meal in menu.meals
        ],
    }


def save(session: Session, payload: PlanIn) -> Plan:
    menu = menu_service.require_menu(session)
    snapshot = _snapshot(menu)

    existing = session.scalar(select(Plan).where(Plan.name == payload.name))
    if existing is not None:
        existing.snapshot = snapshot
        existing.saved_at = datetime.now(timezone.utc)
        session.flush()
        return existing

    plan = Plan(
        id=f"p_{uuid4().hex[:10]}",
        name=payload.name,
        snapshot=snapshot,
    )
    session.add(plan)
    session.flush()
    return plan


def load(session: Session, plan_id: str) -> Menu:
    plan = session.get(Plan, plan_id)
    if plan is None:
        raise NotFoundError(
            "方案不存在",
            hint="刷新页面后再试",
            context={"planId": plan_id},
        )

    snapshot = plan.snapshot or {}
    menu = menu_service.create(
        session,
        MenuCreateIn(
            start_date=date.fromisoformat(snapshot["startDate"]),
            days=int(snapshot.get("days", 7)),
        ),
    )

    by_key = {
        (entry["date"], entry["slot"]): entry for entry in snapshot.get("meals", [])
    }
    for meal in menu.meals:
        entry = by_key.get((meal.date.isoformat(), meal.slot))
        if entry is None:
            continue
        meal.recipe_id = entry.get("recipeId")
        meal.sides = [
            MealSide(recipe_id=side_id, position=position)
            for position, side_id in enumerate(entry.get("sideIds") or [], start=1)
        ]
        meal.locked = bool(entry.get("locked"))

    session.flush()
    return menu


def remove(session: Session, plan_id: str) -> None:
    plan = session.get(Plan, plan_id)
    if plan is None:
        raise NotFoundError(
            "方案不存在",
            hint="刷新页面后再试",
            context={"planId": plan_id},
        )
    session.delete(plan)


def to_out(plan: Plan) -> PlanOut:
    return PlanOut(id=plan.id, name=plan.name, saved_at=plan.saved_at)
