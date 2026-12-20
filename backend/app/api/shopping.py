"""采购清单接口。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.deps import get_session
from app.schemas_shopping import ShoppingListOut
from app.services import shopping_service

router = APIRouter(prefix="/api/shopping", tags=["采购清单"])


@router.get("", response_model=ShoppingListOut | None, summary="当前清单")
def get_list(session: Session = Depends(get_session)) -> ShoppingListOut | None:
    row = shopping_service.current(session)
    return shopping_service.to_out(row) if row else None


@router.post("/generate", response_model=ShoppingListOut, summary="生成清单")
def generate_list(session: Session = Depends(get_session)) -> ShoppingListOut:
    return shopping_service.to_out(shopping_service.generate(session))


@router.get("/export", summary="导出清单")
def export_list(
    format: str = Query(default="csv", pattern="^(csv|txt)$"),
    session: Session = Depends(get_session),
) -> Response:
    content, media_type, filename = shopping_service.export(session, format)
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
