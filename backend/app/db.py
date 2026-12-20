"""数据库连接与会话。

同一份代码同时支持 SQLite（本地）与 Postgres（线上），靠 DATABASE_URL 切换。
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import load_settings

ALEMBIC_CONFIG = Path(__file__).resolve().parents[1] / "alembic.ini"


class Base(DeclarativeBase):
    """所有 ORM 模型的基类。"""


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record) -> None:
    """SQLite 默认不校验外键，这里打开，保证引用完整性规则真的生效。"""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    """懒创建引擎；测试里可以通过 reset_engine() 换库。"""
    global _engine
    if _engine is None:
        url = load_settings().database_url
        is_sqlite = url.startswith("sqlite")
        connect_args = {"check_same_thread": False} if is_sqlite else {}
        _engine = create_engine(url, future=True, connect_args=connect_args, pool_pre_ping=not is_sqlite)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=get_engine(),
            expire_on_commit=False,
            future=True,
        )
    return _session_factory


def reset_engine() -> None:
    """丢弃现有连接与工厂（测试切换数据库时使用）。"""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _session_factory = None


@contextmanager
def session_scope() -> Iterator[Session]:
    """一个请求/一个用例一个事务：正常提交，异常回滚。"""
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def migration_connection() -> Iterator[Connection]:
    """用同一事务执行迁移和写入版本号，串行化同一个数据库的升级。"""
    with get_engine().begin() as connection:
        dialect = connection.dialect.name
        if dialect == "sqlite":
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        elif dialect == "postgresql":
            connection.exec_driver_sql("SELECT pg_advisory_xact_lock(4217789016)")
        yield connection


def init_db(initialize_data: Callable[[Session], None] | None = None) -> None:
    """迁移表结构，可在同一事务内初始化数据。"""
    config = Config(str(ALEMBIC_CONFIG))
    with migration_connection() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        if initialize_data is not None:
            with Session(bind=connection) as session:
                initialize_data(session)
                session.flush()
