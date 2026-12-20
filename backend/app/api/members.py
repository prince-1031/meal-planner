"""成员接口。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.deps import get_session
from app.schemas_menu import MemberIn, MemberOut
from app.services import member_service

router = APIRouter(prefix="/api", tags=["成员"])


@router.get("/members", response_model=list[MemberOut], summary="成员列表")
def list_members(session: Session = Depends(get_session)) -> list[dict]:
    return [member_service.to_out(member) for member in member_service.list_all(session)]


@router.post(
    "/members",
    response_model=MemberOut,
    status_code=status.HTTP_201_CREATED,
    summary="新增成员",
)
def create_member(payload: MemberIn, session: Session = Depends(get_session)) -> dict:
    return member_service.to_out(member_service.create(session, payload))


@router.put("/members/{member_id}", response_model=MemberOut, summary="更新成员")
def update_member(
    member_id: str,
    payload: MemberIn,
    session: Session = Depends(get_session),
) -> dict:
    return member_service.to_out(member_service.update(session, member_id, payload))


@router.delete("/members/{member_id}", status_code=204, summary="删除成员")
def delete_member(member_id: str, session: Session = Depends(get_session)) -> Response:
    member_service.remove(session, member_id)
    return Response(status_code=204)
