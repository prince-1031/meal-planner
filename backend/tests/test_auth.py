"""登录保护、会话失效和跨站写入拦截。"""

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import update

from app.db import reset_engine, session_scope
from app.main import create_app
from app.models import LoginSession
from app.services.auth_service import COOKIE_NAME, MAX_LOGIN_FAILURES

PASSWORD = "临时测试密码：mealweek-example"
WRITE_HEADERS = {"X-MealWeek-Request": "1"}


@pytest.fixture()
def private_client(monkeypatch, tmp_path):
    db = (tmp_path / "private.db").as_posix()
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db}")
    monkeypatch.setenv("MEALWEEK_LOGIN_PASSWORD", PASSWORD)
    monkeypatch.setenv("MEALWEEK_LOGIN_USERNAME", "admin")
    monkeypatch.setenv("MEALWEEK_COOKIE_SECURE", "true")
    monkeypatch.setenv("MEALWEEK_AI_BASE_URL", "")
    reset_engine()
    try:
        with TestClient(create_app(), base_url="https://testserver") as client:
            yield client
    finally:
        reset_engine()


def _login(client, password=PASSWORD):
    return client.post("/api/auth/login", json={"username": "admin", "password": password}, headers=WRITE_HEADERS)


def test_protected_data_login_and_logout(private_client: TestClient) -> None:
    client = private_client
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/auth/status").json() == {"enabled": True, "authenticated": False, "username": None}
    for route in ("/api/bootstrap", "/api/shopping/export", "/media/recipes/r_mapo_tofu.jpg", "/openapi.json"):
        assert client.get(route).status_code == 401
    assert client.post("/api/system/reset", headers=WRITE_HEADERS).status_code == 401
    assert client.post("/api/assistant/ask", json={"question": "番茄能吃吗？"}, headers=WRITE_HEADERS).status_code == 401
    assert _login(client, "wrong-password").status_code == 401
    assert client.cookies.get(COOKIE_NAME) is None

    login = _login(client)
    assert login.json() == {"enabled": True, "authenticated": True, "username": "admin"}
    cookie = login.headers["set-cookie"].lower()
    assert all(flag in cookie for flag in ("httponly", "secure", "samesite=strict"))
    assert login.headers["cache-control"] == "no-store"
    assert client.get("/api/bootstrap").status_code == 200
    assert client.post("/api/assistant/ask", json={"question": "番茄能吃吗？"}, headers=WRITE_HEADERS).status_code == 200
    assert client.get("/media/recipes/r_mapo_tofu.jpg").status_code == 200

    token = client.cookies.get(COOKIE_NAME)
    assert client.post("/api/auth/logout", headers=WRITE_HEADERS).json()["authenticated"] is False
    assert client.cookies.get(COOKIE_NAME) is None
    client.cookies.set(COOKIE_NAME, token)
    assert client.get("/api/bootstrap").status_code == 401


def test_mutations_require_header_and_cors_is_disabled(private_client: TestClient) -> None:
    client = private_client
    assert client.post("/api/auth/login", json={"username": "admin", "password": PASSWORD}).status_code == 403
    assert _login(client).status_code == 200
    assert client.post("/api/system/reset").status_code == 403
    assert client.post("/api/auth/logout").status_code == 403
    response = client.options("/api/system/reset", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "x-mealweek-request",
    })
    assert "access-control-allow-origin" not in response.headers


def test_restart_keeps_session_until_expired_or_credentials_change(private_client: TestClient, monkeypatch) -> None:
    assert _login(private_client).status_code == 200
    token = private_client.cookies.get(COOKIE_NAME)
    with TestClient(create_app(), base_url="https://testserver") as restarted:
        restarted.cookies.set(COOKIE_NAME, token)
        assert restarted.get("/api/bootstrap").status_code == 200
        with session_scope() as session:
            session.execute(update(LoginSession).values(expires_at=1))
        assert restarted.get("/api/bootstrap").status_code == 401

    assert _login(private_client).status_code == 200
    token = private_client.cookies.get(COOKIE_NAME)
    monkeypatch.setenv("MEALWEEK_LOGIN_PASSWORD", "different-password")
    with TestClient(create_app(), base_url="https://testserver") as rotated:
        rotated.cookies.set(COOKIE_NAME, token)
        assert rotated.get("/api/bootstrap").status_code == 401


def test_rate_limit_repeated_bad_credentials(private_client: TestClient) -> None:
    for _ in range(MAX_LOGIN_FAILURES):
        assert _login(private_client, "wrong-password").status_code == 401
    assert _login(private_client).status_code == 429
