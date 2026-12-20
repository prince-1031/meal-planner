"""共享测试夹具：每个测试一个独立的 SQLite 文件。"""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import init_db, reset_engine, session_scope
from app.main import create_app
from app.seed import seed_if_empty

TMP_DIR = Path(__file__).parent / "_tmp"


@pytest.fixture()
def client(monkeypatch):
    TMP_DIR.mkdir(exist_ok=True)
    db_path = TMP_DIR / f"{uuid.uuid4().hex}.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    reset_engine()
    init_db()
    with session_scope() as session:
        seed_if_empty(session)

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

    reset_engine()
    db_path.unlink(missing_ok=True)
