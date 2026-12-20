"""菜单接口。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.deps import get_session
from app.schemas_generate import ApplyIn, GenerateIn, GenerateOut
from app.schemas_menu import DishIn, LockIn, MenuCreateIn, MenuOut, ReplaceIn
from app.services import menu_service

router = APIRouter(prefix="/api/menu", tags=["菜单"])


@router.get("", response_model=MenuOut | None, summary="当前菜单")
def get_menu(session: Session = Depends(get_session)) -> MenuOut | None:
    menu = menu_service.current(session)
    return menu_service.to_out(menu) if menu else None


@router.post(
    "",
    response_model=MenuOut,
    status_code=status.HTTP_201_CREATED,
    summary="新建一周菜单",
)
def create_menu(payload: MenuCreateIn, session: Session = Depends(get_session)) -> MenuOut:
    return menu_service.to_out(menu_service.create(session, payload))


@router.post("/replace", response_model=MenuOut, summary="替换某一餐")
def replace_meal(payload: ReplaceIn, session: Session = Depends(get_session)) -> MenuOut:
    return menu_service.to_out(menu_service.replace(session, payload))


@router.post("/dishes/add", response_model=MenuOut, summary="给某一餐加一道菜")
def add_dish(payload: DishIn, session: Session = Depends(get_session)) -> MenuOut:
    return menu_service.to_out(menu_service.add_dish(session, payload))


@router.post("/dishes/remove", response_model=MenuOut, summary="从某一餐去掉一道菜")
def remove_dish(payload: DishIn, session: Session = Depends(get_session)) -> MenuOut:
    return menu_service.to_out(menu_service.remove_dish(session, payload))


@router.post("/lock", response_model=MenuOut, summary="锁定或解锁某一餐")
def lock_meal(payload: LockIn, session: Session = Depends(get_session)) -> MenuOut:
    return menu_service.to_out(menu_service.set_locked(session, payload))


@router.post("/confirm", response_model=MenuOut, summary="确认菜单")
def confirm_menu(session: Session = Depends(get_session)) -> MenuOut:
    return menu_service.to_out(menu_service.confirm(session))


@router.post("/generate", response_model=GenerateOut, summary="生成候选菜单")
def generate_menu(
    payload: GenerateIn,
    session: Session = Depends(get_session),
) -> GenerateOut:
    return menu_service.generate(session, payload)


@router.post("/apply", response_model=MenuOut, summary="采用一套候选菜单")
def apply_menu(payload: ApplyIn, session: Session = Depends(get_session)) -> MenuOut:
    return menu_service.to_out(menu_service.apply(session, payload))
