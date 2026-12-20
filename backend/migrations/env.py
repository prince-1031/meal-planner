"""Alembic 使用和 FastAPI 相同的数据库配置，不在 ini 中记录连接串。"""

from alembic import context
from sqlalchemy import Connection

from app import models  # noqa: F401 注册全部 ORM 表
from app.db import Base, get_engine, migration_connection


def run_migrations(connection: Connection | None = None) -> None:
    if connection is None:
        context.configure(dialect_name=get_engine().dialect.name, literal_binds=True)
    else:
        context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations()
else:
    supplied_connection = context.config.attributes.get("connection")
    if supplied_connection is not None:
        run_migrations(supplied_connection)
    else:
        with migration_connection() as connection:
            run_migrations(connection)
