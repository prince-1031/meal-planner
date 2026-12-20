"""问答的菜谱上下文、健康提示和可选模型降级。"""

import json

import httpx
import pytest

from app.services import assistant_service


@pytest.fixture(autouse=True)
def disable_model(monkeypatch):
    monkeypatch.setenv("MEALWEEK_AI_BASE_URL", "")


def ask(client, question, **context):
    response = client.post("/api/assistant/ask", json={"question": question, **context})
    assert response.status_code == 200
    return response.json()


def test_recipe_context_and_pairing(client):
    reply = ask(client, "这道菜能吃吗？", recipeId="r_tomato_egg")
    assert reply["mode"] == "local"
    assert "番茄炒蛋" in reply["answer"] and "鸡蛋" in reply["answer"]
    assert reply["relatedRecipes"] == [{"id": "r_tomato_egg", "name": "番茄炒蛋"}]

    reply = ask(client, "这道菜搭配什么好？", recipeId="r_tomato_egg")
    assert "番茄炒蛋" in reply["answer"]
    assert reply["relatedRecipes"]
    assert all(recipe["id"] != "r_tomato_egg" for recipe in reply["relatedRecipes"])


def test_named_ingredients_without_selected_recipe(client):
    assert "番茄" in ask(client, "番茄能吃吗？")["answer"]
    reply = ask(client, "番茄跟鸡蛋能一起吃吗？")
    assert "番茄" in reply["answer"] and "鸡蛋" in reply["answer"]
    assert reply["relatedRecipes"]


def test_follow_up_with_new_suggestions(client):
    topic = "番茄炒蛋搭配什么好？"
    first = ask(client, topic)
    history = [{"role": "user", "content": topic}, {"role": "assistant", "content": first["answer"]}]
    second = ask(client, "那还有别的吗？", history=history)
    assert "番茄炒蛋" in second["answer"]
    assert second["relatedRecipes"]
    assert not {r["id"] for r in first["relatedRecipes"]} & {r["id"] for r in second["relatedRecipes"]}


def test_safety_and_allergy_follow_up_stay_local(client, monkeypatch):
    def unexpected_model(*args):
        pytest.fail("安全问题不应访问模型")

    monkeypatch.setattr(assistant_service, "_request_model", unexpected_model)
    reply = ask(client, "剩饭室温隔夜还能吃吗？")
    assert reply["mode"] == "local"
    assert "丢弃" in reply["answer"]
    assert reply["sources"]

    reply = ask(
        client,
        "番茄炒蛋能吃吗？",
        history=[{"role": "user", "content": "我鸡蛋过敏"}],
    )
    assert reply["mode"] == "local"
    assert "过敏" in reply["answer"]
    assert "番茄炒蛋" in reply["answer"] and "鸡蛋" in reply["answer"]
    assert reply["sources"]


def test_model_uses_server_credentials_and_relevant_recipe_only(client, monkeypatch):
    monkeypatch.setenv("MEALWEEK_AI_BASE_URL", "https://provider.example/v1/")
    monkeypatch.setenv("MEALWEEK_AI_MODEL", "test-model")
    monkeypatch.setenv("MEALWEEK_AI_API_KEY", "test-key")

    def provider(request):
        assert str(request.url) == "https://provider.example/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        sent = json.loads(request.content)
        assert sent["model"] == "test-model"
        system = sent["messages"][0]["content"]
        assert "番茄炒蛋" in system and "鸡蛋" in system
        assert "宫保鸡丁" not in system
        assert sent["messages"][-1] == {"role": "user", "content": "这道菜搭配什么好？"}
        return httpx.Response(200, json={"choices": [{"message": {"content": "可以搭配清炒菜心。"}}]})

    model_client = httpx.Client(transport=httpx.MockTransport(provider))
    monkeypatch.setattr(assistant_service.httpx, "Client", lambda **kwargs: model_client)
    reply = ask(client, "这道菜搭配什么好？", recipeId="r_tomato_egg")
    assert reply["answer"] == "可以搭配清炒菜心。"
    assert reply["mode"] == "model"


def test_failed_model_uses_local_answer(client, monkeypatch):
    monkeypatch.setenv("MEALWEEK_AI_BASE_URL", "https://provider.example/v1")
    monkeypatch.setenv("MEALWEEK_AI_MODEL", "test-model")
    transport = httpx.MockTransport(lambda request: httpx.Response(503))
    model_client = httpx.Client(transport=transport)
    monkeypatch.setattr(assistant_service.httpx, "Client", lambda **kwargs: model_client)

    reply = ask(client, "番茄炒蛋搭配什么好？")
    assert reply["mode"] == "local"
    assert reply["relatedRecipes"]


def test_asks_validate_whitespace_and_history(client):
    assert client.post("/api/assistant/ask", json={"question": "   "}).status_code == 422
    history = [{"role": "user", "content": "番茄"}] * 7
    assert client.post("/api/assistant/ask", json={"question": "能吃吗？", "history": history}).status_code == 422
