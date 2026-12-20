"""食材接口。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.deps import get_session
from app.schemas import IngredientIn, IngredientOut
from app.services import ingredient_service

router = APIRouter(prefix="/api", tags=["食材"])


@router.get("/ingredients", response_model=list[IngredientOut], summary="食材列表")
def list_ingredients(
    zone: str | None = None,
    session: Session = Depends(get_session),
) -> list[IngredientOut]:
    rows = ingredient_service.list_all(session, zone)
    return [IngredientOut.model_validate(row) for row in rows]


@router.post(
    "/ingredients",
    response_model=IngredientOut,
    status_code=status.HTTP_201_CREATED,
    summary="新增食材",
)
def create_ingredient(
    payload: IngredientIn,
    session: Session = Depends(get_session),
) -> IngredientOut:
    return IngredientOut.model_validate(ingredient_service.create(session, payload))


@router.delete("/ingredients/{ingredient_id}", status_code=204, summary="删除食材")
def delete_ingredient(
    ingredient_id: str,
    session: Session = Depends(get_session),
) -> Response:
    ingredient_service.remove(session, ingredient_id)
    return Response(status_code=204)
