"""方案与设置接口。"""

from __future__ import annotations

from fastapi import APIRouter, Body, Depends, Response, status
from sqlalchemy.orm import Session

from app.deps import get_session
from app.schemas_menu import MenuOut
from app.schemas_plan import PlanIn, PlanOut
from app.services import menu_service, plan_service, settings_service

router = APIRouter(prefix="/api", tags=["方案与设置"])


@router.get("/plans", response_model=list[PlanOut], summary="方案列表")
def list_plans(session: Session = Depends(get_session)) -> list[PlanOut]:
    return [plan_service.to_out(plan) for plan in plan_service.list_all(session)]


@router.post(
    "/plans",
    response_model=PlanOut,
    status_code=status.HTTP_201_CREATED,
    summary="保存当前菜单为方案",
)
def save_plan(payload: PlanIn, session: Session = Depends(get_session)) -> PlanOut:
    return plan_service.to_out(plan_service.save(session, payload))


@router.post("/plans/{plan_id}/load", response_model=MenuOut, summary="载入方案")
def load_plan(plan_id: str, session: Session = Depends(get_session)) -> MenuOut:
    return menu_service.to_out(plan_service.load(session, plan_id))


@router.delete("/plans/{plan_id}", status_code=204, summary="删除方案")
def delete_plan(plan_id: str, session: Session = Depends(get_session)) -> Response:
    plan_service.remove(session, plan_id)
    return Response(status_code=204)


@router.get("/settings", summary="读取设置")
def get_settings(session: Session = Depends(get_session)) -> dict:
    return settings_service.get(session)


@router.put("/settings", summary="更新设置")
def update_settings(
    payload: dict = Body(...),
    session: Session = Depends(get_session),
) -> dict:
    return settings_service.update(session, payload)
