"""T10 验收：首屏数据、设置、方案、重置。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_bootstrap_returns_everything(client: TestClient) -> None:
    body = client.get("/api/bootstrap").json()

    assert len(body["recipes"]) == 100
    assert len(body["ingredients"]) == 62
    assert len(body["members"]) == 3
    assert body["menu"] is None
    assert body["settings"]["workdayMinuteLimit"] == 30
    assert body["recipes"][0]["category"]


def test_settings_roundtrip(client: TestClient) -> None:
    current = client.get("/api/settings").json()
    current["workdayMinuteLimit"] = 45
    current["softWeights"]["budget"] = 2.0

    saved = client.put("/api/settings", json=current)

    assert saved.status_code == 200
    assert client.get("/api/settings").json()["workdayMinuteLimit"] == 45
    assert client.get("/api/bootstrap").json()["settings"]["softWeights"]["budget"] == 2.0


def _confirmed_menu(client: TestClient) -> dict:
    generated = client.post(
        "/api/menu/generate", json={"startDate": "2026-10-19", "seed": 42}
    ).json()
    candidate = generated["candidates"][0]
    client.post(
        "/api/menu/apply",
        json={"startDate": "2026-10-19", "meals": candidate["meals"]},
    )
    confirmed = client.post("/api/menu/confirm")
    assert confirmed.status_code == 200
    return confirmed.json()


def test_plan_save_and_load(client: TestClient) -> None:
    _confirmed_menu(client)

    saved = client.post("/api/plans", json={"name": "第 3 周"})
    assert saved.status_code == 201
    plan = saved.json()

    assert len(client.get("/api/plans").json()) == 1

    # 新建一张空菜单，把当前内容冲掉
    client.post("/api/menu", json={"startDate": "2026-10-26"})
    assert all(meal["recipeId"] is None for meal in client.get("/api/menu").json()["meals"])

    loaded = client.post(f"/api/plans/{plan['id']}/load")

    assert loaded.status_code == 200
    meals = loaded.json()["meals"]
    assert len([meal for meal in meals if meal["recipeId"]]) == 14
    assert loaded.json()["startDate"] == "2026-10-19"


def test_plan_delete(client: TestClient) -> None:
    _confirmed_menu(client)
    plan = client.post("/api/plans", json={"name": "临时"}).json()

    assert client.delete(f"/api/plans/{plan['id']}").status_code == 204
    assert client.get("/api/plans").json() == []


def test_reset_restores_seed(client: TestClient) -> None:
    rows = client.get("/api/recipes").json()
    client.delete(f"/api/recipes/{rows[0]['id']}")
    assert len(client.get("/api/recipes").json()) == 99

    resp = client.post("/api/system/reset")

    assert resp.status_code == 200
    assert len(client.get("/api/recipes").json()) == 100
    assert len(client.get("/api/ingredients").json()) == 62
    assert client.get("/api/menu").json() is None
