"""T08 验收：生成器确定性与失败分支。"""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.domain.constraints.base import CheckContext
from app.domain.entities import Meal, Recipe, RecipeItem
from app.domain.errors import NoSolutionError, NotEnoughRecipesError
from app.domain.generator import GenerateOptions, generate
from app.domain.quantity import Quantity

START = date(2026, 10, 19)


def make_recipe(index: int, minutes: int = 20) -> Recipe:
    return Recipe(
        id=f"r{index}",
        name=f"菜{index}",
        category="家常",
        minutes=minutes,
        items=(RecipeItem("i_egg", Quantity.of(1, "piece")),),
    )


def test_not_enough_recipes_raises() -> None:
    recipes = {f"r{i}": make_recipe(i) for i in range(10)}
    context = CheckContext(recipes=recipes, settings={})

    with pytest.raises(NotEnoughRecipesError):
        generate(recipes, context, GenerateOptions(start_date=START, attempts=10), seed=1)


def test_no_solution_when_time_window_impossible() -> None:
    recipes = {f"r{i}": make_recipe(i, minutes=60) for i in range(14)}
    context = CheckContext(
        recipes=recipes,
        settings={"workdayMinuteLimit": 30, "restrictedSlots": ["Mon-Fri:dinner"]},
    )

    with pytest.raises(NoSolutionError):
        generate(recipes, context, GenerateOptions(start_date=START, attempts=20), seed=1)


def test_generator_is_deterministic() -> None:
    recipes = {f"r{i}": make_recipe(i) for i in range(20)}
    context = CheckContext(recipes=recipes, settings={})
    options = GenerateOptions(start_date=START, attempts=50, candidates=3)

    first = generate(recipes, context, options, seed=42)
    second = generate(recipes, context, options, seed=42)

    def signature(candidates):
        return [[meal.recipe_id for meal in candidate.meals] for candidate in candidates]

    assert signature(first) == signature(second)
    assert len(first) == 3
    assert all(len(candidate.meals) == 14 for candidate in first)


def test_quick_recipes_are_reserved_for_restricted_slots() -> None:
    # 刚好五道快手菜，必须全部留给工作日晚餐；一次尝试也应能排出来。
    recipes = {f"r{i}": make_recipe(i, 20 if i < 5 else 60) for i in range(14)}
    context = CheckContext(recipes=recipes, settings={})
    result = generate(recipes, context, GenerateOptions(start_date=START, attempts=1), seed=1)
    meals = result[0].meals
    assert len(meals) == 14
    assert len({meal.recipe_id for meal in meals}) == 14
    assert [(m.date, m.slot) for m in meals] == [
        (START + timedelta(days=day), slot) for day in range(7) for slot in ("lunch", "dinner")
    ]
    assert all(
        recipes[m.recipe_id].minutes <= 30
        for m in meals
        if m.date.weekday() < 5 and m.slot == "dinner"
    )


def test_quick_recipe_shortage_explains_how_many_are_missing() -> None:
    recipes = {f"r{i}": make_recipe(i, 20 if i < 4 else 60) for i in range(14)}
    with pytest.raises(NoSolutionError) as caught:
        generate(recipes, CheckContext(recipes=recipes), GenerateOptions(start_date=START), seed=1)
    assert caught.value.context == {"available": 4, "required": 5}


def test_candidates_can_offer_different_schedules_with_the_same_recipes() -> None:
    recipes = {f"r{i}": make_recipe(i) for i in range(14)}
    result = generate(
        recipes,
        CheckContext(recipes=recipes),
        GenerateOptions(start_date=START, attempts=10, candidates=3),
        seed=42,
    )
    assert len(result) == 3
    assert len({tuple(m.recipe_id for m in c.meals) for c in result}) == 3


def test_restricted_multi_dish_slots_keep_locked_meals() -> None:
    recipes = {f"r{i}": make_recipe(i, 20 if i < 15 else 60) for i in range(42)}
    locked = Meal(START, "dinner", "r0", locked=True, side_ids=("r1", "r2"))
    result = generate(
        recipes,
        CheckContext(recipes=recipes),
        GenerateOptions(start_date=START, attempts=1, dishes_per_meal=3),
        seed=42,
        locked_meals=(locked,),
    )
    meals = result[0].meals
    assert meals[1] == locked
    ids = [rid for meal in meals for rid in meal.dish_ids()]
    assert len(ids) == len(set(ids)) == 42
    assert all(
        recipes[rid].minutes <= 30
        for meal in meals
        if meal.date.weekday() < 5 and meal.slot == "dinner"
        for rid in meal.dish_ids()
    )


def test_generate_api_is_deterministic(client: TestClient) -> None:
    payload = {"startDate": "2026-10-19", "seed": 42}

    first = client.post("/api/menu/generate", json=payload)
    second = client.post("/api/menu/generate", json=payload)

    assert first.status_code == 200
    assert first.json()["seed"] == 42
    assert first.json()["candidates"] == second.json()["candidates"]


def test_locked_side_dish_conflict_explains_which_meal_to_unlock() -> None:
    recipes = {f"r{i}": make_recipe(i) for i in range(20)}
    recipes["r1"] = make_recipe(1, minutes=60)
    locked = Meal(START, "dinner", "r0", locked=True, side_ids=("r1",))
    with pytest.raises(NoSolutionError) as error:
        generate(
            recipes,
            CheckContext(recipes=recipes),
            GenerateOptions(START),
            seed=7,
            locked_meals=(locked,),
        )
    assert error.value.context["lockedSlots"] == [locked.key()]
    assert "周一晚餐" in error.value.hint and "菜1" in error.value.hint
    assert "解锁" in error.value.hint


def test_generate_candidates_have_14_unique_meals(client: TestClient) -> None:
    body = client.post("/api/menu/generate", json={"startDate": "2026-10-19", "seed": 7}).json()

    assert len(body["candidates"]) == 3
    for candidate in body["candidates"]:
        ids = [meal["recipeId"] for meal in candidate["meals"]]
        assert len(ids) == 14
        assert len(set(ids)) == 14


def test_changed_limit_reports_locked_dinner_and_allows_recovery(client: TestClient) -> None:
    week = {"startDate": START.isoformat()}
    dinner = {"date": START.isoformat(), "slot": "dinner"}
    assert client.post("/api/menu", json=week).status_code == 201
    meal = {**dinner, "recipeId": "r_tomato_egg"}
    assert client.post("/api/menu/replace", json=meal).is_success
    assert client.post("/api/menu/lock", json={**dinner, "locked": True}).is_success
    settings = client.get("/api/settings").json()
    original = settings["workdayMinuteLimit"]
    settings["workdayMinuteLimit"] = 10
    assert client.put("/api/settings", json=settings).is_success

    conflict = client.post("/api/menu/generate", json=week)
    assert conflict.status_code == 422
    error = conflict.json()["error"]
    assert error["code"] == "E_NO_SOLUTION"
    assert "番茄炒蛋" in error["hint"] and "解锁" in error["hint"]

    settings["workdayMinuteLimit"] = original
    assert client.put("/api/settings", json=settings).is_success
    result = client.post("/api/menu/generate", json={**week, "seed": 42})
    assert result.is_success
    for candidate in result.json()["candidates"]:
        assert candidate["meals"][1]["recipeId"] == "r_tomato_egg"


def test_generate_returns_seed_when_omitted(client: TestClient) -> None:
    body = client.post("/api/menu/generate", json={"startDate": "2026-10-19"}).json()

    assert isinstance(body["seed"], int)


def test_apply_candidate_creates_filled_menu(client: TestClient) -> None:
    body = client.post("/api/menu/generate", json={"startDate": "2026-10-19", "seed": 42}).json()
    candidate = body["candidates"][0]

    resp = client.post(
        "/api/menu/apply",
        json={"startDate": "2026-10-19", "meals": candidate["meals"]},
    )

    assert resp.status_code == 200
    menu = resp.json()
    assert menu["state"] == "draft"
    assert len([meal for meal in menu["meals"] if meal["recipeId"]]) == 14


def test_generate_with_too_few_recipes(client: TestClient) -> None:
    rows = client.get("/api/recipes").json()
    for row in rows[10:]:
        assert client.delete(f"/api/recipes/{row['id']}").status_code == 204

    resp = client.post("/api/menu/generate", json={"startDate": "2026-10-19"})

    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "E_RECIPES_NOT_ENOUGH"
