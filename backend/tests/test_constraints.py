"""T07 验收：六条约束的判定，以及替换时的拦截。"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from app.domain.constraints.base import CheckContext
from app.domain.constraints.hard import (
    AvoidDislikedConstraint,
    NoRepeatConstraint,
    TimeLimitConstraint,
)
from app.domain.constraints.soft import (
    BudgetConstraint,
    ReuseConstraint,
    TasteVarietyConstraint,
)
from app.domain.entities import Ingredient, Meal, Member, Recipe, RecipeItem, WeeklyMenu
from app.domain.quantity import Quantity

MONDAY = date(2026, 10, 19)
SATURDAY = date(2026, 10, 24)


def make_recipe(rid, name, minutes=20, tags=(), items=()):
    return Recipe(
        id=rid,
        name=name,
        category="家常",
        minutes=minutes,
        tags=tuple(tags),
        items=tuple(
            RecipeItem(ingredient_id=i, quantity=Quantity.of(a, u)) for i, a, u in items
        ),
    )


def make_menu(meals) -> WeeklyMenu:
    return WeeklyMenu(
        id="m1",
        start_date=MONDAY,
        meals=tuple(Meal(date=d, slot=s, recipe_id=r) for d, s, r in meals),
    )


def test_no_repeat_detects_duplicates() -> None:
    recipes = {"r1": make_recipe("r1", "番茄炒蛋")}
    menu = make_menu([(MONDAY, "lunch", "r1"), (MONDAY, "dinner", "r1")])

    result = NoRepeatConstraint().check(menu, CheckContext(recipes=recipes))

    assert result.passed is False
    assert "重复" in result.reasons[0]


def test_avoid_disliked_reports_member_and_meal() -> None:
    recipes = {"r1": make_recipe("r1", "土豆炖牛肉", items=[("i_beef", "500", "g")])}
    ingredients = {"i_beef": Ingredient("i_beef", "牛肉", "肉蛋", "g", Decimal("0.09"))}
    members = (Member("m1", "小李", frozenset({"i_beef"})),)
    menu = make_menu([(MONDAY, "dinner", "r1")])

    result = AvoidDislikedConstraint().check(
        menu, CheckContext(recipes=recipes, ingredients=ingredients, members=members)
    )

    assert result.passed is False
    assert "小李" in result.reasons[0]
    assert "牛肉" in result.reasons[0]


def test_time_limit_only_applies_to_weekday_dinner() -> None:
    recipes = {"r1": make_recipe("r1", "冬瓜排骨汤", minutes=60)}
    settings = {"workdayMinuteLimit": 30, "restrictedSlots": ["Mon-Fri:dinner"]}

    weekday = make_menu([(MONDAY, "dinner", "r1")])
    weekend = make_menu([(SATURDAY, "dinner", "r1")])

    assert TimeLimitConstraint().check(weekday, CheckContext(recipes=recipes, settings=settings)).passed is False
    assert TimeLimitConstraint().check(weekend, CheckContext(recipes=recipes, settings=settings)).passed is True


def test_budget_scores_full_when_within_limit() -> None:
    recipes = {"r1": make_recipe("r1", "牛肉", items=[("i_beef", "500", "g")])}
    ingredients = {"i_beef": Ingredient("i_beef", "牛肉", "肉蛋", "g", Decimal("0.1"))}
    menu = make_menu([(MONDAY, "dinner", "r1")])

    result = BudgetConstraint().check(
        menu,
        CheckContext(recipes=recipes, ingredients=ingredients, budget=Decimal("100")),
    )

    assert result.score == 100
    assert result.reasons == ()


def test_budget_flags_overspend() -> None:
    recipes = {"r1": make_recipe("r1", "牛肉", items=[("i_beef", "500", "g")])}
    ingredients = {"i_beef": Ingredient("i_beef", "牛肉", "肉蛋", "g", Decimal("0.1"))}
    menu = make_menu([(MONDAY, "dinner", "r1")])

    result = BudgetConstraint().check(
        menu,
        CheckContext(recipes=recipes, ingredients=ingredients, budget=Decimal("30")),
    )

    assert result.score < 100
    assert "超出预算" in result.reasons[0]


def test_taste_variety_penalises_three_in_a_row() -> None:
    recipes = {f"r{i}": make_recipe(f"r{i}", f"辣菜{i}", tags=["辣"]) for i in range(3)}
    menu = make_menu(
        [
            (MONDAY, "lunch", "r0"),
            (MONDAY, "dinner", "r1"),
            (date(2026, 10, 20), "lunch", "r2"),
        ]
    )

    result = TasteVarietyConstraint().check(menu, CheckContext(recipes=recipes))

    assert result.score == 90
    assert "连续 3 餐" in result.reasons[0]


def test_reuse_scores_shared_ingredients() -> None:
    recipes = {
        "r1": make_recipe("r1", "A", items=[("i_egg", "2", "piece")]),
        "r2": make_recipe("r2", "B", items=[("i_egg", "1", "piece")]),
        "r3": make_recipe("r3", "C", items=[("i_salt", "1", "g")]),
    }
    menu = make_menu(
        [(MONDAY, "lunch", "r1"), (MONDAY, "dinner", "r2"), (date(2026, 10, 20), "lunch", "r3")]
    )

    result = ReuseConstraint().check(menu, CheckContext(recipes=recipes))

    assert result.score == 50


def _new_menu(client: TestClient) -> None:
    assert client.post("/api/menu", json={"startDate": "2026-10-19"}).status_code == 201


def test_replace_duplicate_recipe_blocked(client: TestClient) -> None:
    _new_menu(client)
    assert (
        client.post(
            "/api/menu/replace",
            json={"date": "2026-10-19", "slot": "lunch", "recipeId": "r_tomato_egg"},
        ).status_code
        == 200
    )

    resp = client.post(
        "/api/menu/replace",
        json={"date": "2026-10-19", "slot": "dinner", "recipeId": "r_tomato_egg"},
    )

    assert resp.status_code == 409
    assert "重复" in resp.json()["error"]["hint"]


def test_replace_disliked_recipe_blocked(client: TestClient) -> None:
    _new_menu(client)

    resp = client.post(
        "/api/menu/replace",
        json={"date": "2026-10-19", "slot": "dinner", "recipeId": "r_beef_potato"},
    )

    assert resp.status_code == 409
    assert "小李" in resp.json()["error"]["hint"]


def test_replace_overtime_weekday_dinner_blocked(client: TestClient) -> None:
    _new_menu(client)

    resp = client.post(
        "/api/menu/replace",
        json={"date": "2026-10-19", "slot": "dinner", "recipeId": "r_wintermelon_soup"},
    )

    assert resp.status_code == 409
    assert "超过" in resp.json()["error"]["hint"]
