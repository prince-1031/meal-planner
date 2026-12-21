from datetime import date
from decimal import Decimal

import pytest

from app.domain.constraints.base import CheckContext
from app.domain.constraints.registry import MenuScorer
from app.domain.entities import Ingredient, Meal, Recipe, RecipeItem, WeeklyMenu
from app.domain.quantity import Quantity

START = date(2026, 10, 19)


def evaluate(budget, extra=(), weights=None):
    ingredients = {
        "rice": Ingredient("rice", "米", "主食", "kg", Decimal("10")),
        "bread": Ingredient("bread", "面包", "主食", "piece", Decimal("4")),
        "oil": Ingredient("oil", "油", "调料", "ml"),
    }
    items = (RecipeItem("rice", Quantity.of(250, "g")), *extra)
    context = CheckContext(
        recipes={"r": Recipe("r", "饭", "主食", 10, items)},
        ingredients=ingredients,
        settings={"people": 4, "baseServings": 2, "softWeights": weights or {}},
        budget=Decimal(budget) if budget else None,
    )
    menu = WeeklyMenu("m", START, (Meal(START, "lunch", "r"),))
    return MenuScorer(context).evaluate(menu)


def test_unknown_inputs_are_explained_and_not_rewarded():
    oil = RecipeItem("oil", Quantity.of(2, "ml"))
    card = evaluate(
        "20",
        (
            oil,
            oil,
            RecipeItem("bread", Quantity.of(2, "slice")),
            RecipeItem("rice", Quantity.hint_of("适量")),
        ),
    )
    assert card.estimate.subtotal == Decimal("5.00")
    assert card.budget_status == "unknown"
    assert [g.reason for g in card.estimate.gaps] == [
        "missing_price",
        "unit_mismatch",
        "unknown_amount",
    ]
    assert card.factors[0].score is None
    assert card.total == 50  # taste 100, reuse 0, no budget bonus


def test_subtotal_can_prove_overspend_even_if_some_prices_are_missing():
    card = evaluate("4", (RecipeItem("oil", Quantity.of(2, "ml")),))
    assert card.budget_status == "over"
    assert card.factors[0].score == 75
    assert "1.00 元" in card.reasons[0]


def test_exact_budget_and_disabled_weights():
    card = evaluate("5", weights={"taste": 0, "reuse": 1, "budget": 3})
    assert card.budget_status == "within" and card.total == 75
    assert evaluate(None).budget_status == "unset"
    assert evaluate(None, weights={"taste": 0, "reuse": 0}).total == 0


def test_candidates_report_the_scores_used_for_sorting(client):
    payload = {"startDate": START.isoformat(), "budget": "60", "seed": 7, "attempts": 10}
    result = client.post("/api/menu/generate", json=payload)
    assert result.status_code == 200
    rows = result.json()["candidates"]
    assert rows and [r["score"] for r in rows] == sorted((r["score"] for r in rows), reverse=True)
    for row in rows:
        assert isinstance(row["cost"]["subtotal"], str)
        active = [f for f in row["factors"] if f["score"] is not None]
        assert row["score"] == round(
            sum(f["score"] * f["weight"] for f in active) / sum(f["weight"] for f in active)
        )


@pytest.mark.parametrize(
    "change,code", [("date", 422), ("duplicate", 422), ("missing", 409), ("side", 409)]
)
def test_invalid_candidate_keeps_existing_menu(client, change, code):
    payload = {"startDate": START.isoformat()}
    original = client.post("/api/menu", json=payload).json()
    assert original["id"]
    result = client.post("/api/menu/generate", json={**payload, "attempts": 10, "seed": 7})
    meals = result.json()["candidates"][0]["meals"]
    if change == "date":
        meals[0]["date"] = "2026-11-05"
    elif change == "duplicate":
        meals.append(meals[0])
    elif change == "missing":
        meals[0]["recipeId"] = "deleted-recipe"
    else:
        meals[0]["sideIds"].append(meals[0]["recipeId"])
    response = client.post("/api/menu/apply", json={**payload, "meals": meals})
    assert response.status_code == code
    assert client.get("/api/menu").json() == original


def test_stale_preview_does_not_replace_locked_menu_or_shopping_list(client):
    week = {"startDate": START.isoformat()}
    preview = client.post("/api/menu/generate", json={**week, "seed": 42}).json()["candidates"][0]
    assert client.post("/api/menu/apply", json={**week, "meals": preview["meals"]}).is_success
    lock = {"date": START.isoformat(), "slot": "lunch", "locked": True}
    assert client.post("/api/menu/lock", json=lock).is_success
    assert client.post("/api/menu/confirm").is_success
    assert client.post("/api/shopping/generate").is_success
    menu = client.get("/api/menu").json()
    shopping = client.get("/api/shopping").json()
    assert shopping["items"]

    # A different tab still has a candidate with another lunch.
    meals = preview["meals"]
    meals[0]["recipeId"], meals[2]["recipeId"] = meals[2]["recipeId"], meals[0]["recipeId"]
    result = client.post("/api/menu/apply", json={**week, "meals": meals})
    assert result.status_code == 409 and "锁定餐次已变化" in result.text
    assert client.get("/api/menu").json() == menu
    assert client.get("/api/shopping").json() == shopping
