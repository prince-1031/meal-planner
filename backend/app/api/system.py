"""系统接口：首屏数据与重置。"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.deps import get_session
from app.schemas import IngredientOut
from app.seed import reset_data
from app.services import (
    ingredient_service,
    member_service,
    menu_service,
    plan_service,
    recipe_service,
    settings_service,
)

router = APIRouter(prefix="/api", tags=["系统"])


@router.get("/bootstrap", summary="首屏数据：一次取全")
def bootstrap(session: Session = Depends(get_session)) -> dict:
    menu = menu_service.current(session)
    return {
        "recipes": [
            recipe_service.to_out(row).model_dump(by_alias=True, mode="json")
            for row in recipe_service.list_all(session)
        ],
        "ingredients": [
            IngredientOut.model_validate(row).model_dump(by_alias=True, mode="json")
            for row in ingredient_service.list_all(session)
        ],
        "members": [
            member_service.to_out(row) for row in member_service.list_all(session)
        ],
        "menu": (
            menu_service.to_out(menu).model_dump(by_alias=True, mode="json")
            if menu
            else None
        ),
        "settings": settings_service.get(session),
        "plans": [
            plan_service.to_out(row).model_dump(by_alias=True, mode="json")
            for row in plan_service.list_all(session)
        ],
    }


@router.post("/system/reset", summary="恢复示例数据")
def reset(session: Session = Depends(get_session)) -> dict:
    reset_data(session)
    return {"ok": True}
