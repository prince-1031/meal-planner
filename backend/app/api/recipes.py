"""菜谱接口。"""

from __future__ import annotations

import time
from pathlib import Path

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.deps import get_session
from app.domain.errors import ValidationError
from app.schemas import RecipeIn, RecipeOut
from app.services import recipe_service

router = APIRouter(prefix="/api", tags=["菜谱"])

UPLOAD_DIR = Path(__file__).resolve().parents[1] / "static" / "uploads" / "recipes"
ALLOWED_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


@router.get("/recipes", response_model=list[RecipeOut], summary="菜谱列表")
def list_recipes(
    keyword: str | None = None,
    category: str | None = None,
    max_minutes: int | None = Query(default=None, alias="maxMinutes", ge=1),
    session: Session = Depends(get_session),
) -> list[RecipeOut]:
    rows = recipe_service.list_all(session, keyword, category, max_minutes)
    return [recipe_service.to_out(recipe) for recipe in rows]


@router.post(
    "/recipes",
    response_model=RecipeOut,
    status_code=status.HTTP_201_CREATED,
    summary="新增菜谱",
)
def create_recipe(payload: RecipeIn, session: Session = Depends(get_session)) -> RecipeOut:
    return recipe_service.to_out(recipe_service.create(session, payload))


@router.put("/recipes/{recipe_id}", response_model=RecipeOut, summary="更新菜谱")
def update_recipe(
    recipe_id: str,
    payload: RecipeIn,
    session: Session = Depends(get_session),
) -> RecipeOut:
    return recipe_service.to_out(recipe_service.update(session, recipe_id, payload))


@router.post("/recipes/{recipe_id}/image", response_model=RecipeOut, summary="上传菜谱封面")
async def upload_recipe_image(
    recipe_id: str,
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> RecipeOut:
    extension = ALLOWED_TYPES.get(file.content_type or "")
    if extension is None:
        raise ValidationError(
            "只支持 JPG、PNG 或 WebP 图片",
            hint="换一张图片再试",
        )
    data = await file.read()
    if len(data) > 5 * 1024 * 1024:
        raise ValidationError(
            "图片不能超过 5 MB",
            hint="压缩后再上传",
        )

    filename = f"{recipe_id}{extension}"
    url = f"/media/uploads/recipes/{filename}?v={time.time_ns()}"
    recipe = recipe_service.set_image(session, recipe_id, url)

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    target = UPLOAD_DIR / filename
    target.write_bytes(data)
    for old in UPLOAD_DIR.glob(f"{recipe_id}.*"):
        if old != target:
            old.unlink(missing_ok=True)
    return recipe_service.to_out(recipe)


@router.delete("/recipes/{recipe_id}", status_code=204, summary="删除菜谱")
def delete_recipe(recipe_id: str, session: Session = Depends(get_session)) -> Response:
    recipe_service.remove(session, recipe_id)
    return Response(status_code=204)
