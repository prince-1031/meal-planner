"""T09 验收：清单汇总、状态、导出。"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from app.domain.aggregator import build
from app.domain.entities import Ingredient, Meal, Recipe, RecipeItem, WeeklyMenu
from app.domain.quantity import Quantity

MONDAY = date(2026, 10, 19)


def ing(ingredient_id: str, name: str, zone: str, unit: str, price: str | None = None):
    return Ingredient(
        id=ingredient_id,
        name=name,
        zone=zone,
        default_unit=unit,
        price=Decimal(price) if price else None,
    )


def recipe(rid: str, name: str, items) -> Recipe:
    built = []
    for ingredient_id, amount, unit in items:
        # amount 为 None 时，第三个字段放提示语（如「适量」）
        quantity = Quantity.hint_of(unit) if amount is None else Quantity.of(amount, unit)
        built.append(RecipeItem(ingredient_id, quantity))
    return Recipe(id=rid, name=name, category="家常", minutes=20, items=tuple(built))


def test_aggregator_matches_hand_calculation() -> None:
    ingredients = {
        "i_egg": ing("i_egg", "鸡蛋", "肉蛋", "piece", "1.2"),
        "i_tomato": ing("i_tomato", "番茄", "蔬菜", "piece", "4"),
        "i_oil": ing("i_oil", "食用油", "调料", "ml", "0.012"),
        "i_salt": ing("i_salt", "盐", "调料", "g", "0.003"),
        "i_noodle": ing("i_noodle", "面条", "主食", "g", "0.01"),
        "i_greens": ing("i_greens", "青菜", "蔬菜", "g", "0.008"),
    }
    recipes = {
        "r1": recipe("r1", "番茄炒蛋", [
            ("i_egg", "3", "piece"),
            ("i_tomato", "2", "piece"),
            ("i_oil", "1", "tbsp"),
            ("i_salt", None, "适量"),
        ]),
        "r2": recipe("r2", "番茄鸡蛋面", [
            ("i_egg", "2", "piece"),
            ("i_tomato", "1", "piece"),
            ("i_noodle", "200", "g"),
            ("i_salt", None, "适量"),
        ]),
        "r3": recipe("r3", "清炒时蔬", [
            ("i_greens", "400", "g"),
            ("i_oil", "1", "tbsp"),
            ("i_salt", None, "适量"),
        ]),
    }
    menu = WeeklyMenu(
        id="m1",
        start_date=MONDAY,
        meals=(
            Meal(MONDAY, "lunch", "r1"),
            Meal(MONDAY, "dinner", "r2"),
            Meal(date(2026, 10, 20), "lunch", "r3"),
        ),
    )

    items = build(menu, recipes, ingredients)
    by_name = {item.name: item for item in items}

    assert by_name["鸡蛋"].amount == Decimal("5")
    assert by_name["鸡蛋"].unit_id == "piece"
    assert by_name["番茄"].amount == Decimal("3")
    assert by_name["食用油"].amount == Decimal("2")
    assert by_name["食用油"].unit_id == "tbsp"
    assert by_name["面条"].amount == Decimal("200")
    assert "盐" not in by_name

    assert [item.zone for item in items][:2] == ["蔬菜", "蔬菜"]
    assert by_name["鸡蛋"].sources == ("番茄炒蛋", "番茄鸡蛋面")


def test_generate_requires_confirmed_menu(client: TestClient) -> None:
    client.post("/api/menu", json={"startDate": "2026-10-19"})

    resp = client.post("/api/shopping/generate")

    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "E_STATE"


def test_scaled_counts_are_rounded_after_combining() -> None:
    ingredients = {"egg": ing("egg", "鸡蛋", "肉蛋", "piece")}
    recipes = {
        "r1": recipe("r1", "炒蛋", [("egg", "1", "piece")]),
        "r2": recipe("r2", "蛋汤", [("egg", "1", "piece")]),
    }
    menu = WeeklyMenu(id="m1", start_date=MONDAY, meals=(
        Meal(MONDAY, "lunch", "r1"), Meal(MONDAY, "dinner", "r2"),
    ))
    # 半份 + 半份 = 1 个，而不是两道菜各向上取整后买 2 个。
    assert build(menu, recipes, ingredients, servings=Decimal("0.5"))[0].amount == 1
    assert build(menu, recipes, ingredients, servings=Decimal("0.75"))[0].amount == 2


def test_same_ingredient_with_incompatible_units_stays_separate() -> None:
    ingredients = {"egg": ing("egg", "鸡蛋", "肉蛋", "piece")}
    recipes = {"r1": recipe("r1", "蛋饼", [
        ("egg", "1", "piece"), ("egg", "50", "g"),
    ])}
    menu = WeeklyMenu(id="m1", start_date=MONDAY, meals=(Meal(MONDAY, "lunch", "r1"),))
    items = build(menu, recipes, ingredients)
    assert {(item.unit_id, item.amount) for item in items} == {("piece", Decimal(1)), ("g", Decimal(50))}


def _confirmed_menu(client: TestClient) -> list[dict]:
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
    return confirmed.json()["meals"]


def test_generate_list_and_export_csv(client: TestClient) -> None:
    _confirmed_menu(client)

    resp = client.post("/api/shopping/generate")

    assert resp.status_code == 200
    body = resp.json()
    assert body["state"] == "valid"
    assert body["items"]
    assert all(item["sources"] for item in body["items"])

    exported = client.get("/api/shopping/export", params={"format": "csv"})

    assert exported.status_code == 200
    assert exported.content.startswith(b"\xef\xbb\xbf")
    text = exported.content.decode("utf-8-sig")
    assert text.splitlines()[0] == "分区,食材,数量,单位,来源"


def test_editing_menu_invalidates_list(client: TestClient) -> None:
    meals = _confirmed_menu(client)
    client.post("/api/shopping/generate")

    target = meals[0]
    used = {rid for meal in meals for rid in [meal["recipeId"], *meal.get("sideIds", [])]}
    avoided = {"i_beef", "i_cilantro", "i_shrimp"}
    spare = [
        row
        for row in client.get("/api/recipes").json()
        if row["id"] not in used
        and not avoided & {item["ingredientId"] for item in row["items"]}
    ]
    assert spare

    replaced = client.post(
        "/api/menu/replace",
        json={
            "date": target["date"],
            "slot": target["slot"],
            "recipeId": spare[0]["id"],
        },
    )
    assert replaced.status_code == 200

    current = client.get("/api/shopping").json()
    assert current["state"] == "stale"

    exported = client.get("/api/shopping/export", params={"format": "csv"})
    assert exported.status_code == 409
    assert exported.json()["error"]["code"] == "E_STATE"


def test_large_quantities_keep_base_unit_precision() -> None:
    ingredients = {
        "rice": ing("rice", "米", "主食", "g"),
        "oil": ing("oil", "油", "调料", "ml"),
    }
    recipes = {"r": recipe("r", "示例", [
        ("rice", "0.7", "kg"), ("rice", "700", "g"),
        ("oil", "1", "l"), ("oil", "501", "ml"),
    ])}
    menu = WeeklyMenu(id="m", start_date=MONDAY, meals=(Meal(MONDAY, "lunch", "r"),))
    assert {(i.unit_id, i.amount) for i in build(menu, recipes, ingredients)} == {
        ("kg", Decimal("1.4")), ("l", Decimal("1.501"))
    }


def test_fractional_amount_survives_reload_and_exports(client: TestClient, monkeypatch) -> None:
    from app.domain.aggregator import AggregatedItem
    from app.services import shopping_service

    _confirmed_menu(client)
    item = AggregatedItem("rice", "米", "主食", Decimal("1.4"), "kg", ("米饭",))
    monkeypatch.setattr(shopping_service, "aggregate", lambda *args, **kwargs: [item])
    created = client.post("/api/shopping/generate")
    assert created.status_code == 200
    assert client.get("/api/shopping").json()["items"][0]["amount"] == "1.4"
    assert "米,1.4,kg" in client.get("/api/shopping/export?format=csv").text
    assert "米 1.4 kg" in client.get("/api/shopping/export?format=txt").text
