"""FastAPI 依赖：数据库会话。"""

from __future__ import annotations

from typing import Iterator

from sqlalchemy.orm import Session

from app.db import session_scope


def get_session() -> Iterator[Session]:
    """一个请求一个事务：正常提交，异常回滚。"""
    with session_scope() as session:
        yield session
