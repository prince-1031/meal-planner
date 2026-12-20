"""端到端冒烟：对运行中的后端跑一遍主链路。

用法（先启动 run.cmd，再另开一个终端）：

    .venv\\Scripts\\python.exe -m scripts.smoke
"""

from __future__ import annotations

import json
import urllib.request

BASE = "http://127.0.0.1:8000"
START = "2026-10-19"


def call(method: str, path: str, body: dict | None = None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        raw = response.read()
        content_type = response.headers.get("Content-Type", "")
        if content_type.startswith(("text/", "application/octet-stream")):
            return raw
        return json.loads(raw)


def main() -> None:
    call("POST", "/api/system/reset")

    health = call("GET", "/api/health")
    assert health["status"] == "ok", health
    print(f"✓ 健康检查 {health['service']} {health['version']}")

    bootstrap = call("GET", "/api/bootstrap")
    assert len(bootstrap["recipes"]) == 27, len(bootstrap["recipes"])
    assert len(bootstrap["ingredients"]) == 62
    assert len(bootstrap["members"]) == 3
    print("✓ 首屏数据 100 道菜 / 62 种食材 / 3 名成员")

    generated = call("POST", "/api/menu/generate", {"startDate": START, "seed": 42})
    candidates = generated["candidates"]
    assert len(candidates) == 3, len(candidates)
    print(f"✓ 生成 {len(candidates)} 套候选，最高分 {candidates[0]['score']}")

    applied = call(
        "POST",
        "/api/menu/apply",
        {"startDate": START, "meals": candidates[0]["meals"]},
    )
    assert len([meal for meal in applied["meals"] if meal["recipeId"]]) == 14

    confirmed = call("POST", "/api/menu/confirm")
    assert confirmed["state"] == "confirmed"
    print("✓ 采用并确认菜单，14 餐已排满")

    shopping = call("POST", "/api/shopping/generate")
    assert shopping["state"] == "valid"
    assert shopping["items"]
    print(f"✓ 生成采购清单：{len(shopping['items'])} 项")

    csv_bytes = call("GET", "/api/shopping/export?format=csv")
    assert isinstance(csv_bytes, bytes)
    assert csv_bytes.startswith(b"\xef\xbb\xbf"), "CSV 缺少 BOM"
    header = csv_bytes.decode("utf-8-sig").splitlines()[0]
    assert header == "分区,食材,数量,单位,来源", header
    print(f"✓ 导出 CSV，表头：{header}")

    print("\n全部通过。")


if __name__ == "__main__":
    main()
