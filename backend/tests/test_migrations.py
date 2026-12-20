"""验证 Alembic 可接入没有版本号的旧数据库。"""

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import inspect

from app.db import ALEMBIC_CONFIG, get_engine, init_db, reset_engine


@pytest.mark.parametrize("legacy_revision", ["0001_baseline", "0002_recipe_media_and_sides"])
def test_unversioned_sqlite_is_upgraded_without_losing_data(tmp_path, monkeypatch, legacy_revision):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'legacy.db').as_posix()}")
    reset_engine()
    try:
        config = Config(str(ALEMBIC_CONFIG))
        command.upgrade(config, legacy_revision)
        engine = get_engine()
        with engine.begin() as connection:
            connection.exec_driver_sql("DROP TABLE alembic_version")
            connection.exec_driver_sql(
                "INSERT INTO recipes (id, name, category, minutes, tags, steps) "
                "VALUES ('r_custom', 'custom', 'other', 20, '[]', 'keep me')"
            )
            if legacy_revision != "0001_baseline":
                connection.exec_driver_sql(
                    "UPDATE recipes SET image_url = '/media/custom.jpg' WHERE id = 'r_custom'"
                )

        init_db()
        init_db()

        with engine.connect() as connection:
            assert connection.exec_driver_sql("SELECT version_num FROM alembic_version").scalar_one() == "0003_login_sessions"
            name, steps, image_url = connection.exec_driver_sql(
                "SELECT name, steps, image_url FROM recipes WHERE id = 'r_custom'"
            ).one()
            assert (name, steps) == ("custom", "keep me")
            assert image_url == (None if legacy_revision == "0001_baseline" else "/media/custom.jpg")
            assert inspect(connection).has_table("meal_sides")
            assert {index["name"] for index in inspect(connection).get_indexes("login_sessions")} == {
                "ix_login_sessions_expires_at"
            }
            assert connection.exec_driver_sql("PRAGMA foreign_key_check").all() == []
        command.check(config)
    finally:
        reset_engine()
