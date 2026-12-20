"""系统类接口：健康检查，用于部署验证与冷启动预热。"""

from __future__ import annotations

from fastapi import APIRouter

from app.config import load_settings

router = APIRouter(prefix="/api", tags=["系统"])


@router.get("/health", summary="健康检查")
def health() -> dict[str, str]:
    """返回服务名与版本，用于部署后确认后端已就绪。"""
    settings = load_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.version,
    }
