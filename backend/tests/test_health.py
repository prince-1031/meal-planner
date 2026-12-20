"""T01 验收：健康检查、统一错误结构、CORS。"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.domain.errors import DuplicateError
from app.main import create_app


def build_client() -> TestClient:
    """每个测试造一个新应用，避免互相污染；额外挂一条专门抛错的测试路由。"""
    app = create_app()

    @app.get("/__test/duplicate", include_in_schema=False)
    def raise_duplicate() -> None:
        raise DuplicateError(
            message="菜谱「番茄炒蛋」已存在",
            hint="换一个名字，或编辑已有菜谱",
            context={"name": "番茄炒蛋"},
        )

    return TestClient(app, raise_server_exceptions=False)


def test_health_returns_ok() -> None:
    resp = build_client().get("/api/health")

    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"]
    assert body["version"]


def test_root_points_to_docs_and_health() -> None:
    body = build_client().get("/").json()

    assert body["docs"] == "/docs"
    assert body["health"] == "/api/health"


def test_business_error_has_unified_shape() -> None:
    resp = build_client().get("/__test/duplicate")

    assert resp.status_code == 409
    error = resp.json()["error"]
    assert error["code"] == "E_DUPLICATE"
    assert error["message"] == "菜谱「番茄炒蛋」已存在"
    assert error["hint"] == "换一个名字，或编辑已有菜谱"
    assert error["context"] == {"name": "番茄炒蛋"}


def test_cors_allows_dev_origin() -> None:
    resp = build_client().options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert resp.status_code == 200
    assert resp.headers["access-control-allow-origin"] == "http://localhost:5173"
