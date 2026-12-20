# 一周食单 · 后端

FastAPI + SQLAlchemy，提供菜谱、菜单与采购清单接口。

## 目录

```text
app/
  main.py        应用装配（CORS、异常、路由、启动建表与种子）
  config.py      环境变量
  api/           路由
  domain/        领域模型与规则（纯 Python，可单独测试）
  services/      用例编排
  repositories/  数据访问
  seed.py        示例数据
tests/           接口与领域测试
```

## 环境

本机已安装 Python 3.15，项目使用 `backend/.venv`（不提交仓库）。

新机器第一次准备：

```powershell
py -3.15 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

> 若 `py -3.15 -m venv` 卡在 ensurepip，可改用 `--without-pip` 创建，
> 再把系统 Python 的 `pip` 包复制进 `.venv\Lib\site-packages`。

## 运行

```bat
run.cmd
```

或：

```powershell
.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

- 接口文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/api/health>

## 测试

```powershell
.venv\Scripts\python.exe -m pytest
```

## 数据

- 首次启动自动建表并写入示例数据（100 道菜、62 种食材、3 名成员）。
- 重置：`.venv\Scripts\python.exe -m scripts.reset_db`
- 查看：`.venv\Scripts\python.exe -m scripts.inspect_db`

## 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./mealweek.db` | 本地 SQLite；线上填 Postgres |
| `CORS_ORIGINS` | `http://localhost:5173,...` | 允许的前端来源，逗号分隔 |
| `APP_VERSION` | `0.1.0` | 健康检查返回的版本号 |
| `AUTO_INIT` | `1` | 设为 0 可跳过启动时的建表与种子 |
