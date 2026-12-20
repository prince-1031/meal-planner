"""应用配置：全部来自环境变量，本地与线上共用同一份代码。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _split_csv(raw: str) -> tuple[str, ...]:
    """把逗号分隔的字符串切成元组，忽略空白项。"""
    return tuple(item.strip() for item in raw.split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    """运行期配置。"""

    app_name: str
    version: str
    debug: bool
    cors_origins: tuple[str, ...]
    database_url: str
    login_username: str = "admin"
    login_password: str = field(default="", repr=False)
    secure_cookie: bool = False
    ai_base_url: str = ""
    ai_api_key: str = field(default="", repr=False)
    ai_model: str = ""


def load_settings() -> Settings:
    """每次调用都重新读取环境变量，便于测试时用 monkeypatch 覆盖。"""
    username = os.getenv("MEALWEEK_LOGIN_USERNAME", "admin").strip() or "admin"
    password = os.getenv("MEALWEEK_LOGIN_PASSWORD", "")
    if password and (len(username) > 128 or len(password) > 1024 or not password.strip()):
        raise ValueError("请配置有效的 MEALWEEK_LOGIN_USERNAME 和 MEALWEEK_LOGIN_PASSWORD")
    return Settings(
        app_name=os.getenv("APP_NAME", "一周食单 API"),
        version=os.getenv("APP_VERSION", "0.1.0"),
        debug=os.getenv("DEBUG", "0").lower() in {"1", "true", "yes"},
        cors_origins=_split_csv(
            os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            )
        ),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./mealweek.db"),
        login_username=username,
        login_password=password,
        secure_cookie=os.getenv("MEALWEEK_COOKIE_SECURE", "false").lower() in {"1", "true", "yes"},
        ai_base_url=os.getenv("MEALWEEK_AI_BASE_URL", "").strip(),
        ai_api_key=os.getenv("MEALWEEK_AI_API_KEY", "").strip(),
        ai_model=os.getenv("MEALWEEK_AI_MODEL", "").strip(),
    )
