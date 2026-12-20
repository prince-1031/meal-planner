"""FastAPI 应用装配：中间件、异常处理、路由注册。

这个文件是唯一的组装点：路由、异常、CORS 都在这里接上。
业务逻辑不写在这里。
"""

from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import assistant, auth, health, ingredients, members, menu, plans, recipes, shopping, system
from app.config import load_settings
from app.db import init_db
from app.domain.errors import MealWeekError, ValidationError
from app.seed import initialize_data

logger = logging.getLogger("meal_week")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时迁移数据库并初始化示例数据。AUTO_INIT=0 可跳过。"""
    if os.getenv("AUTO_INIT", "1") == "1":
        init_db(initialize_data)
    yield


def create_app() -> FastAPI:
    """创建应用实例。测试里可以多次调用，互不影响。"""
    settings = load_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description="菜谱、菜单与采购清单服务。接口文档见 /docs。",
        lifespan=lifespan,
    )

    media_dir = Path(__file__).resolve().parent / "static"
    media_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/media", StaticFiles(directory=media_dir), name="media")

    auth.install_auth(app, settings)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[] if settings.login_password else list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(MealWeekError)
    async def handle_business_error(request: Request, exc: MealWeekError) -> JSONResponse:
        """业务异常统一渲染成 {"error": {...}}。"""
        return JSONResponse(status_code=exc.status_code, content=exc.to_payload())

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """把 Pydantic 的校验错误也收进同一套结构，前端只认一种格式。"""
        details = "；".join(
            f"{'.'.join(str(part) for part in error['loc'][1:]) or 'body'}：{error['msg']}"
            for error in exc.errors()
        )
        wrapped = ValidationError(
            message=f"请求参数不合法：{details}",
            hint="请检查字段类型、必填项与取值范围",
        )
        return JSONResponse(status_code=422, content=wrapped.to_payload())

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        """兜底：未预期异常不把堆栈丢给用户，详细内容进日志。"""
        logger.exception("未处理的异常：%s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "E_INTERNAL",
                    "message": "服务器内部错误",
                    "hint": "请稍后重试；若持续出现，请查看后端日志",
                    "context": {},
                }
            },
        )

    app.include_router(health.router)
    app.include_router(ingredients.router)
    app.include_router(recipes.router)
    app.include_router(assistant.router)
    app.include_router(members.router)
    app.include_router(menu.router)
    app.include_router(shopping.router)
    app.include_router(plans.router)
    app.include_router(system.router)

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {"service": settings.app_name, "docs": "/docs", "health": "/api/health"}

    return app


app = create_app()
