"""T05 验收：成员与忌口接口。"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_seed_members(client: TestClient) -> None:
    rows = client.get("/api/members").json()

    assert len(rows) == 3
    names = {row["name"] for row in rows}
    assert {"小王", "小李", "小张"} <= names


def test_create_member_with_avoids(client: TestClient) -> None:
    resp = client.post(
        "/api/members",
        json={"name": "小陈", "avoidIds": ["i_cilantro", "i_shrimp"]},
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "小陈"
    assert set(body["avoidIds"]) == {"i_cilantro", "i_shrimp"}


def test_duplicate_member_rejected(client: TestClient) -> None:
    payload = {"name": "小陈", "avoidIds": []}
    assert client.post("/api/members", json=payload).status_code == 201

    resp = client.post("/api/members", json=payload)

    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "E_DUPLICATE"


def test_unknown_avoid_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/members",
        json={"name": "小周", "avoidIds": ["i_不存在"]},
    )

    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "E_NOT_FOUND"


def test_update_member_replaces_avoids(client: TestClient) -> None:
    created = client.post(
        "/api/members", json={"name": "小吴", "avoidIds": ["i_beef"]}
    ).json()

    resp = client.put(
        f"/api/members/{created['id']}",
        json={"name": "小吴", "avoidIds": ["i_shrimp"]},
    )

    assert resp.status_code == 200
    assert resp.json()["avoidIds"] == ["i_shrimp"]


def test_delete_member(client: TestClient) -> None:
    created = client.post("/api/members", json={"name": "小郑", "avoidIds": []}).json()

    assert client.delete(f"/api/members/{created['id']}").status_code == 204
    assert len(client.get("/api/members").json()) == 3
