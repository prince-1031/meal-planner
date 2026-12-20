"""T02 验收：建表、种子数据、幂等、Decimal 往返。"""

from __future__ import annotations

import uuid
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.db import init_db, reset_engine, session_scope
from app.models import Ingredient, Member, Recipe, RecipeItem, Setting
from app.seed import reset_data, seed_if_empty, sync_seed_images

TMP_DIR = Path(__file__).parent / "_tmp"


@pytest.fixture()
def temp_db(monkeypatch):
    """每个测试一个独立的 SQLite 文件，互不影响。
    不用 pytest 的 tmp_path：沙箱会把系统临时目录拦掉，这里固定放在 tests/_tmp。"""
    TMP_DIR.mkdir(exist_ok=True)
    db_path = TMP_DIR / f"{uuid.uuid4().hex}.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    reset_engine()
    init_db()
    yield
    reset_engine()
    db_path.unlink(missing_ok=True)


def _counts(session) -> tuple[int, int, int, int]:
    return (
        session.scalar(select(func.count()).select_from(Recipe)),
        session.scalar(select(func.count()).select_from(Ingredient)),
        session.scalar(select(func.count()).select_from(RecipeItem)),
        session.scalar(select(func.count()).select_from(Member)),
    )


def test_seed_creates_expected_rows(temp_db) -> None:
    with session_scope() as session:
        assert seed_if_empty(session) is True

    with session_scope() as session:
        recipes, ingredients, items, members = _counts(session)

    assert recipes == 100
    assert ingredients == 62
    assert members == 3
    assert items >= 100


def test_seed_is_idempotent(temp_db) -> None:
    with session_scope() as session:
        assert seed_if_empty(session) is True
    with session_scope() as session:
        assert seed_if_empty(session) is False

    with session_scope() as session:
        assert _counts(session)[0] == 100


def test_amount_roundtrips_as_decimal(temp_db) -> None:
    with session_scope() as session:
        seed_if_empty(session)

    with session_scope() as session:
        item = session.scalar(
            select(RecipeItem).where(RecipeItem.amount.is_not(None)).limit(1)
        )

    assert item is not None
    assert isinstance(item.amount, Decimal)


def test_hint_items_have_no_amount(temp_db) -> None:
    with session_scope() as session:
        seed_if_empty(session)
        hints = session.scalars(
            select(RecipeItem).where(RecipeItem.hint.is_not(None))
        ).all()

    assert hints, "示例数据里应有“适量/少许”这类提示量"
    assert all(item.amount is None for item in hints)


def test_settings_row_has_defaults(temp_db) -> None:
    with session_scope() as session:
        seed_if_empty(session)

    with session_scope() as session:
        row = session.get(Setting, 1)

    assert row is not None
    assert row.payload["workdayMinuteLimit"] == 30
    assert row.payload["generator"]["candidates"] == 3


def test_reset_rebuilds_seed_data(temp_db) -> None:
    with session_scope() as session:
        seed_if_empty(session)
    with session_scope() as session:
        reset_data(session)

    with session_scope() as session:
        assert _counts(session)[0] == 100


def test_sync_seed_images_fills_empty_but_keeps_uploads(temp_db) -> None:
    """旧库缺封面时补上示例图，但用户上传的照片不能被覆盖。"""
    with session_scope() as session:
        seed_if_empty(session)

    with session_scope() as session:
        session.get(Recipe, "r_mapo_tofu").image_url = None
        session.get(Recipe, "r_tomato_egg").image_url = "/media/recipes/r_tomato_egg.jpg?v=123"

    with session_scope() as session:
        assert sync_seed_images(session) >= 1

    with session_scope() as session:
        assert session.get(Recipe, "r_mapo_tofu").image_url == "/media/recipes/r_mapo_tofu.jpg"
        assert session.get(Recipe, "r_tomato_egg").image_url.endswith("?v=123")
