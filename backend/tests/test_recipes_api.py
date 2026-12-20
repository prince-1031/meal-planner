"""T04 验收：菜谱与食材接口。"""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import init_db, reset_engine, session_scope
from app.main import create_app
from app.seed import seed_if_empty

TMP_DIR = Path(__file__).parent / "_tmp"


@pytest.fixture()
def client(monkeypatch):
    TMP_DIR.mkdir(exist_ok=True)
    db_path = TMP_DIR / f"{uuid.uuid4().hex}.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    reset_engine()
    init_db()
    with session_scope() as session:
        seed_if_empty(session)

    app = create_app()
    with TestClient(app) as test_client:
        yield test_client

    reset_engine()
    db_path.unlink(missing_ok=True)


def recipe_payload(name: str = "测试菜") -> dict:
    return {
        "name": name,
        "category": "家常",
        "minutes": 20,
        "tags": ["测试"],
        "steps": "随便炒一炒",
        "items": [
            {"ingredientId": "i_egg", "amount": "2", "unit": "piece"},
            {"ingredientId": "i_salt", "hint": "适量"},
        ],
    }


def test_list_returns_seed_recipes(client: TestClient) -> None:
    resp = client.get("/api/recipes")

    assert resp.status_code == 200
    assert len(resp.json()) == 100


def test_filter_by_max_minutes(client: TestClient) -> None:
    rows = client.get("/api/recipes", params={"maxMinutes": 15}).json()

    assert rows
    assert all(row["minutes"] <= 15 for row in rows)


def test_keyword_matches_ingredient_name(client: TestClient) -> None:
    rows = client.get("/api/recipes", params={"keyword": "番茄"}).json()

    names = {row["name"] for row in rows}
    assert "番茄炒蛋" in names


def test_create_recipe_returns_rendered_quantities(client: TestClient) -> None:
    resp = client.post("/api/recipes", json=recipe_payload())

    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "测试菜"
    assert body["items"][0]["text"] == "2 个"
    assert body["items"][1]["text"] == "适量"
    assert len(client.get("/api/recipes").json()) == 101


def test_duplicate_name_rejected(client: TestClient) -> None:
    assert client.post("/api/recipes", json=recipe_payload()).status_code == 201

    resp = client.post("/api/recipes", json=recipe_payload())

    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "E_DUPLICATE"


def test_unknown_ingredient_rejected(client: TestClient) -> None:
    payload = recipe_payload("神秘菜")
    payload["items"] = [{"ingredientId": "i_不存在", "amount": "1", "unit": "g"}]

    resp = client.post("/api/recipes", json=payload)

    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "E_NOT_FOUND"


def test_zero_amount_rejected(client: TestClient) -> None:
    payload = recipe_payload("零量菜")
    payload["items"] = [{"ingredientId": "i_egg", "amount": "0", "unit": "piece"}]

    resp = client.post("/api/recipes", json=payload)

    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "E_VALIDATE"


def test_delete_referenced_ingredient_is_blocked(client: TestClient) -> None:
    resp = client.delete("/api/ingredients/i_egg")

    assert resp.status_code == 409
    error = resp.json()["error"]
    assert error["code"] == "E_REFERENCED"
    assert "番茄炒蛋" in error["hint"]
    assert error["context"]["ingredientId"] == "i_egg"


def test_ingredient_create_and_delete(client: TestClient) -> None:
    created = client.post(
        "/api/ingredients",
        json={"name": "秋葵", "zone": "蔬菜", "defaultUnit": "g", "price": "0.02"},
    )

    assert created.status_code == 201
    ingredient_id = created.json()["id"]

    assert client.delete(f"/api/ingredients/{ingredient_id}").status_code == 204


def test_ingredient_list_shape(client: TestClient) -> None:
    rows = client.get("/api/ingredients").json()

    assert len(rows) == 62
    assert rows[0]["defaultUnit"]
    assert "zone" in rows[0]
