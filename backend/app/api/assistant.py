"""小助手问答接口。"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Response
from pydantic import Field, StringConstraints

from app.schemas import CamelModel
from app.services import assistant_service

router = APIRouter(prefix="/api/assistant", tags=["小助手"])


class Turn(CamelModel):
    role: Literal["user", "assistant"]
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)]


class AskIn(CamelModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    recipe_id: str | None = Field(default=None, min_length=1, max_length=40)
    history: list[Turn] = Field(default_factory=list, max_length=6)


class RelatedRecipe(CamelModel):
    id: str
    name: str


class Source(CamelModel):
    label: str
    url: str


class AskOut(CamelModel):
    answer: str
    mode: Literal["local", "model"]
    related_recipes: list[RelatedRecipe]
    sources: list[Source]


@router.post("/ask", response_model=AskOut, summary="咨询食材和菜谱")
def ask(payload: AskIn, response: Response) -> AskOut:
    reply, mode = assistant_service.ask(
        payload.question,
        payload.recipe_id,
        [turn.model_dump() for turn in payload.history],
    )
    response.headers["Cache-Control"] = "no-store"
    return AskOut(
        answer=reply.answer,
        mode=mode,
        related_recipes=[RelatedRecipe(id=recipe.id, name=recipe.name) for recipe in reply.related_recipes],
        sources=[Source(label=label, url=url) for label, url in reply.sources],
    )
