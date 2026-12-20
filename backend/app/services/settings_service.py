"""设置：单行 JSON，整体读写。"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Setting


def get(session: Session) -> dict:
    row = session.get(Setting, 1)
    return dict(row.payload) if row and row.payload else {}


def update(session: Session, payload: dict) -> dict:
    row = session.get(Setting, 1)
    if row is None:
        row = Setting(id=1, payload=payload)
        session.add(row)
    else:
        row.payload = payload
    session.flush()
    return dict(row.payload)
