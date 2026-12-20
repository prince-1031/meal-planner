"""T06 验收：菜单创建、状态迁移、替换与锁定。"""

from __future__ import annotations

from fastapi.testclient import TestClient

START = "2026-10-19"


def create_menu(client: TestClient) -> dict:
    resp = client.post("/api/menu", json={"startDate": START})
    assert resp.status_code == 201
    return resp.json()


def recipe_ids(client: TestClient) -> list[str]:
    return [row["id"] for row in client.get("/api/recipes").json()]


def test_no_menu_initially(client: TestClient) -> None:
    assert client.get("/api/menu").json() is None


def test_create_menu_generates_14_slots(client: TestClient) -> None:
    menu = create_menu(client)

    assert menu["state"] == "draft"
    assert len(menu["meals"]) == 14
    assert {meal["slot"] for meal in menu["meals"]} == {"lunch", "dinner"}
    assert all(meal["recipeId"] is None for meal in menu["meals"])


def test_confirm_empty_menu_rejected(client: TestClient) -> None:
    create_menu(client)

    resp = client.post("/api/menu/confirm")

    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "E_STATE"
    assert resp.json()["error"]["context"]["missing"] == 14


def test_replace_without_menu_returns_404(client: TestClient) -> None:
    resp = client.post(
        "/api/menu/replace",
        json={"date": START, "slot": "lunch", "recipeId": "r_tomato_egg"},
    )

    assert resp.status_code == 404


def test_replace_sets_recipe_and_keeps_draft(client: TestClient) -> None:
    create_menu(client)

    resp = client.post(
        "/api/menu/replace",
        json={"date": START, "slot": "lunch", "recipeId": "r_tomato_egg"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["state"] == "draft"
    filled = [meal for meal in body["meals"] if meal["recipeId"]]
    assert len(filled) == 1
    assert filled[0]["recipeId"] == "r_tomato_egg"


def test_replace_unknown_recipe_rejected(client: TestClient) -> None:
    create_menu(client)

    resp = client.post(
        "/api/menu/replace",
        json={"date": START, "slot": "lunch", "recipeId": "r_不存在"},
    )

    assert resp.status_code == 404


def test_lock_empty_meal_rejected(client: TestClient) -> None:
    create_menu(client)

    resp = client.post(
        "/api/menu/lock",
        json={"date": START, "slot": "lunch", "locked": True},
    )

    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "E_VALIDATE"


def test_locked_meal_cannot_be_replaced(client: TestClient) -> None:
    create_menu(client)
    client.post(
        "/api/menu/replace",
        json={"date": START, "slot": "lunch", "recipeId": "r_tomato_egg"},
    )
    client.post(
        "/api/menu/lock",
        json={"date": START, "slot": "lunch", "locked": True},
    )

    resp = client.post(
        "/api/menu/replace",
        json={"date": START, "slot": "lunch", "recipeId": "r_cola_wing"},
    )

    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "E_STATE"


def test_fill_all_then_confirm(client: TestClient) -> None:
    # 单人餐：每餐 2 道菜（人数 + 1）
    settings = client.get("/api/settings").json()
    settings["people"] = 1
    client.put("/api/settings", json=settings)

    menu = create_menu(client)

    # 必须挑合规的菜：不含忌口食材、且工作日晚上不超过 30 分钟
    avoided = {"i_beef", "i_cilantro", "i_shrimp"}
    rows = client.get("/api/recipes").json()
    safe = [
        row
        for row in rows
        if row["minutes"] <= 30
        and not avoided & {item["ingredientId"] for item in row["items"]}
    ]
    assert len(safe) >= 28

    for index, meal in enumerate(menu["meals"]):
        resp = client.post(
            "/api/menu/replace",
            json={
                "date": meal["date"],
                "slot": meal["slot"],
                "recipeId": safe[index]["id"],
            },
        )
        assert resp.status_code == 200, resp.json()

        side = client.post(
            "/api/menu/dishes/add",
            json={
                "date": meal["date"],
                "slot": meal["slot"],
                "recipeId": safe[14 + index]["id"],
            },
        )
        assert side.status_code == 200, side.json()

    resp = client.post("/api/menu/confirm")

    assert resp.status_code == 200
    assert resp.json()["state"] == "confirmed"


def test_regenerate_keeps_locked_meal(client: TestClient) -> None:
    generated = client.post(
        "/api/menu/generate", json={"startDate": "2026-11-02", "seed": 1}
    ).json()
    client.post(
        "/api/menu/apply",
        json={"startDate": "2026-11-02", "meals": generated["candidates"][0]["meals"]},
    )

    menu = client.get("/api/menu").json()
    target = menu["meals"][0]
    client.post(
        "/api/menu/lock",
        json={"date": target["date"], "slot": target["slot"], "locked": True},
    )
    before = client.get("/api/menu").json()["meals"][0]

    again = client.post(
        "/api/menu/generate", json={"startDate": "2026-11-02", "seed": 2}
    ).json()
    candidate_meal = next(
        meal
        for meal in again["candidates"][0]["meals"]
        if meal["date"] == target["date"] and meal["slot"] == target["slot"]
    )
    assert candidate_meal["recipeId"] == before["recipeId"]

    applied = client.post(
        "/api/menu/apply",
        json={"startDate": "2026-11-02", "meals": again["candidates"][0]["meals"]},
    )
    assert applied.status_code == 200, applied.json()
    after = client.get("/api/menu").json()["meals"][0]
    assert after["recipeId"] == before["recipeId"]
    assert after["locked"] is True
