# 一周食单 · 家庭菜单与采购清单

周一晚餐已经定了番茄炒蛋，临时把工作日晚餐的做饭时间从半小时缩短到十分钟，剩下几天怎么排？

一周食单把「已经定好的菜」和「可以调整的餐次」分开处理。锁定项与新规则冲突时，先告诉用户哪一餐需要调整。菜单确认后，采购清单按超市分区汇总，同一项食材可以追溯到用它的菜。

[本地运行](#本地运行) · [排餐算法](backend/app/domain/generator.py) · [评分依据](docs/SCORING.md) · [菜单状态](backend/app/services/menu_service.py) · [采购汇总](backend/app/domain/aggregator.py) · [部署](#部署)

| 锁定用餐安排，局部重排 | 按分区采购，勾选已买食材 |
| :---: | :---: |
| <img src="docs/menu-doodles-mobile.jpg" width="270" alt="手机端每周午餐和晚餐安排"> | <img src="docs/shopping-refined-mobile.jpg" width="270" alt="手机端分区采购清单与食材用量"> |

## 一个可以复现的排餐冲突

1. 在示例数据中给周一晚餐选番茄炒蛋并锁定。菜谱需要 15 分钟，此时工作日晚餐上限是 30 分钟。
2. 把上限改为 10 分钟，重新生成。锁定餐次不能替换，重复随机抽样也解决不了这个冲突。
3. 系统在抽样前返回 `E_NO_SOLUTION`，提示具体餐次、菜名和时长。解锁后可以重新安排，也可以恢复原上限，保留这顿晚餐。

[接口回归用例](backend/tests/test_generator.py)完整执行创建、换菜、锁定、修改设置、失败和恢复。想只验证这个场景，在已安装开发依赖的 backend 目录运行 `python -m pytest -k changed_limit`。

## 排餐和采购的规则

| 问题 | 实现 |
| --- | --- |
| 快手菜被午餐用完，晚餐怎么办？ | [生成器](backend/app/domain/generator.py)排除忌口与已锁定菜品，检查快手菜是否够用。先安排选择少的餐次，最后按日期还原显示顺序。 |
| 偏好和禁忌冲突时听谁的？ | [硬约束](backend/app/domain/constraints/hard.py)检查重复、忌口与时长。[软约束](backend/app/domain/constraints/soft.py)只参与排序。相同输入与种子便于复现，随机抽样不保证全局最优。 |
| 菜谱分两步放油，算复用吗？ | 同一道菜的食材先去重，再统计跨菜复用。采购时则要把两次用量都加上。见[评分测试](backend/tests/test_constraints.py)。 |
| 菜单中途换了菜，旧清单还能用吗？ | [菜单服务](backend/app/services/menu_service.py)将改动后的菜单退回草稿，[采购服务](backend/app/services/shopping_service.py)阻止过期清单导出。勾选进度只保存在当前浏览器。 |

## 用量与预算

同一种食材的 700 g 和 0.7 kg 合并为 **1.4 kg**。先按克或毫升累计，再取整并转换为展示单位，避免整公斤取整。保存、重新读取、CSV 和文本导出共用这一结果。[采购回归测试](backend/tests/test_shopping.py)覆盖了换算与导出。旧清单已丢失的小数需要重新生成才能恢复。

估价和采购使用相同的份数比例。没有定价的食材、提示量和无法换算的单位不参与估算。例如只有每个面包的单价时，不能直接拿它乘面包片数。候选卡展示已计价小计、缺失原因和排序时使用的各项得分。计价不全时，已知小计超出预算就提示超支，否则预算项暂不计分。

**生成后又改了菜单怎么办？** 点击「采用」时，服务会重新核对日期、锁定餐次、菜谱可用性和硬约束，再替换当前菜单。若校验失败，会保留原菜单和购物清单。[回归测试](backend/tests/test_candidate_decisions.py)覆盖旧方案试图改动已锁定午餐的情况。

## 工程结构

- [React 与 TypeScript](web/src/pages/MenuPage.tsx)处理排餐、换菜和锁定，[TanStack Query](web/src/api/queries.ts)负责请求与刷新。
- [FastAPI](backend/app/main.py)接收请求，服务层负责数据库事务，领域层用普通 Python 对象独立执行排餐和汇总。
- 默认使用 SQLite，部署可切换 PostgreSQL。做饭助手默认走本地规则，排餐和采购不依赖外部模型。

## 本地运行

需要 Python 3.12+ 与 Node 18+。

**1. 后端**

```powershell
cd backend
py -3.12 -m venv .venv                     # 首次
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\run.cmd
```

启动后可访问以下地址。

- 接口文档 <http://127.0.0.1:8000/docs>
- 健康检查 <http://127.0.0.1:8000/api/health>

首次启动会自动建表并写入示例数据（100 道菜、62 种食材、3 名成员），其中 80 道菜附有示例照片，另 20 道使用分类插画。
图片来源与许可见 `docs/图片来源.md`，替换照片时请同步更新署名和许可信息。

**2. 前端**

```powershell
cd web
npm ci
npm run dev
```

打开 <http://localhost:5173>。Vite 会把 `/api` 代理到 `127.0.0.1:8000`。

本地开发时，后端进程设置 `MEALWEEK_LOGIN_PASSWORD` 即可启用管理员登录，用户名默认 `admin`，可用 `MEALWEEK_LOGIN_USERNAME` 修改。未设置密码时直接进入应用。本地通过 HTTP 测试时使用默认的 `MEALWEEK_COOKIE_SECURE=false`。

<details>
<summary>手机预览与前端目录</summary>

**3. 手机上打开**

仅在可信局域网内测试，先设置登录密码。双击 `web\dev-mobile.cmd`，它会带 `--host` 启动并打印一个 `Network:` 地址；
手机连同一个 Wi-Fi，打开这个地址即可。电脑上的热更新会同步到手机。

页面是移动优先的响应式布局，并带了 Web App Manifest：iPhone Safari 或
Android Chrome 里选「添加到主屏幕」，就能像 App 一样全屏打开。

**4. 改 UI 时看实时效果**

开发服务器跑着的时候，桌面浏览器打开：

```text
http://localhost:5173/mobile-preview.html
```

这是一个 390px 的手机预览页，里面嵌的是真实应用（可切 375 / 390 / 430 宽）。
改代码保存后会自动热更新，适合和 VS Code 并排摆两个窗口。

常见改动位置：

| 想改什么 | 文件 |
| --- | --- |
| 主色、圆角、阴影、字体 | `web/tailwind.config.js` |
| 按钮、卡片、输入框、弹窗 | `web/src/components/ui.tsx` |
| 顶部栏、底部 Tab、整体布局 | `web/src/components/AppShell.tsx` |
| 单个页面 | `web/src/pages/*.tsx` |
| 美食插画 | `web/src/components/FoodArt.tsx` |
| 菜品配图 | `backend/app/static/recipes/`（文件名即菜谱 id）与 `backend/app/seed/recipe_images.json` |

</details>

<details>
<summary>做饭助手与模型配置</summary>

在网页打开小助手，选择一道菜后可以问「这道菜我能吃吗」，也可以问「今晚的菜怎么搭配」。默认由本地菜谱和规则回答，后端无需访问模型服务。已配置的模型请求失败时会返回本地回答，页面会显示本次回答使用的模式。

如需接入兼容 OpenAI Chat Completions 的模型，在自行启动的后端进程中设置以下环境变量。Docker Compose 部署从项目根目录的 `.env` 读取它们。

| 变量 | 填写方式 |
| --- | --- |
| `MEALWEEK_AI_BASE_URL` | 模型服务的基础地址，如 `https://api.openai.com/v1`，或从后端容器可达的 Ollama 地址 `http://ollama:11434/v1`。 |
| `MEALWEEK_AI_API_KEY` | 服务商要求时填写密钥。不要求密钥的本地服务可留空。 |
| `MEALWEEK_AI_MODEL` | 服务商提供的模型标识，使用 Ollama 时填写已下载的模型名。 |

填好地址和模型名后重启后端。Docker 部署重新运行原来的 `docker compose up -d` 启动命令。密钥留在后端配置，不要提交 `.env` 或写进前端变量。[Chat Completions 参考](https://developers.openai.com/api/reference/resources/chat) · [Ollama 兼容接口](https://docs.ollama.com/api/openai-compatibility)

启用模型后，普通饮食问答会发送当前问题、最近的对话和与问题相关的菜名及食材。过敏、保存等被识别为食品安全或健康相关的问题会在本地回答。家庭成员、忌口设置、菜单和采购数据不会自动加入对话。自行部署到公网时，请先配置登录密码再接入模型。

</details>

## 测试

```powershell
cd backend
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe -m scripts.smoke   # 会写入示例数据，仅对独立测试实例执行
```

另开终端，在项目根目录验证另开终端，在项目根目录验证前端。先安装 web 依赖，再执行以下命令。

```sh
cd web
npm run build
npm run check:pages
```

[页面检查](web/scripts/render-check.tsx)使用内存中的示例菜单渲染各条路由，分别核对应用外壳和页面主标题。它可以发现首屏错误，点击、表单提交和浏览器存储仍需交互验证。

## 部署

默认是单管理员工作区，Docker Compose 通过 Nginx 转发请求，数据库使用持久化卷。

<details>
<summary>Linux、Docker Compose 与数据库迁移</summary>

### 单台 Linux 服务器（Docker Compose）

安装 Docker Engine 和 Compose 插件后，先在项目根目录创建 `.env`，可从 [`.env.example`](.env.example) 复制。填写独立的高强度管理员密码 `MEALWEEK_LOGIN_PASSWORD`，用户名默认为 `admin`，也可以设置 `MEALWEEK_LOGIN_USERNAME`。密码含 `$` 时，用单引号把密码包起来，避免 Compose 展开其中的字符。`.env` 已加入 Git 忽略规则。[Docker Compose 环境变量文档](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/)

从项目根目录运行以下命令：

```sh
docker compose config --quiet
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:8080/api/health
```

默认入口为服务器上的 `127.0.0.1:8080`，可在项目根目录的 `.env` 中用 `MEALWEEK_PORT` 修改端口。前端和 API 使用同一个地址，Nginx 转发 `/api` 与 `/media`。在自己电脑上可用 `ssh -N -L 8080:127.0.0.1:8080 用户名@服务器地址` 建立隧道，再打开 `http://127.0.0.1:8080`。

首次启动会初始化演示数据。SQLite 数据和新上传的图片分别保存在 `database`、`uploads` 两个 Docker 数据卷，重建容器时保留。使用 `docker compose down` 停止，`docker compose down -v` 会删除这两个数据卷。已有本机数据迁移时需另外备份和复制数据库及上传图片。

浏览器打开页面后，用 `.env` 配置的管理员账号登录。通过 SSH 隧道访问本地 HTTP 时使用默认的 `MEALWEEK_COOKIE_SECURE=false`。如需公开访问，让服务器上的反向代理通过 HTTPS 转发到该入口，在 `.env` 中设 `MEALWEEK_COOKIE_SECURE=true`，再运行 `docker compose up -d` 应用配置。管理员可以查看和修改同一份数据，分享公开地址前请确认图片授权。

#### 在同一台服务器上运行 PostgreSQL

在项目根目录的 `.env` 中设置独立的数据库密码 `MEALWEEK_POSTGRES_PASSWORD`。用单独的 Compose 项目名和服务器回环端口 `8081` 启动，便于和原 SQLite 实例并行验证。PostgreSQL 通过 Docker 内部网络连接，其数据保存在该项目的 `postgres_data` 卷。

```sh
export MEALWEEK_PORT=8081
docker compose -p mealweek-postgres -f compose.yaml -f compose.postgres.yaml config --quiet
docker compose -p mealweek-postgres -f compose.yaml -f compose.postgres.yaml up -d --build --wait
curl -fsS http://127.0.0.1:8081/api/health
```

通过 SSH 隧道访问时，把命令的远端转发端口改成 `8081`。若需要在同一浏览器同时检查两个实例，请用普通窗口和无痕窗口分别登录。登录 Cookie 按主机区分，两个端口共用同一主机名时会使用同一个 Cookie。更新 PostgreSQL 实例时沿用项目名、配置文件和端口，停止时给 `down` 带上相同的 `-p` 和 `-f` 参数。该密码用于首次创建数据库用户，已运行的数据库需要在 PostgreSQL 中修改用户密码后，再更新 `.env`。[PostgreSQL 官方 Docker 镜像说明](https://hub.docker.com/_/postgres/)

如果已经有托管 PostgreSQL，可只使用 `compose.yaml`。把服务商提供的连接串填入 `.env` 的 `DATABASE_URL`，使用 `postgresql+psycopg://` 前缀并保留原有 SSL 参数。手动拼接连接串时，对用户名和密码中的 URL 保留字符进行编码。该值留空时使用原来的 SQLite 数据卷。

切换到空的 PostgreSQL 数据库时，首次启动会创建表并载入演示数据。原 SQLite 文件、菜单和采购清单仍在原实例中。要继续使用原有业务数据，需要另外备份并迁移 SQLite 内容，同时迁移相应的上传图片。

### 托管平台（Vercel、Render、Neon）

| 组件 | 平台 | 要点 |
| --- | --- | --- |
| 前端 | Vercel | 根目录 `web/`，构建 `npm run build`，输出 `dist` |
| 后端 | Render | 使用 `backend/render.yaml`，免费实例 15 分钟休眠 |
| 数据库 | Neon | 免费 Postgres；把连接串填到 `DATABASE_URL` |

步骤：

1. Neon 建库，拿到 `DATABASE_URL`。
2. Render 导入仓库，识别 `backend/render.yaml`，填 `DATABASE_URL` 与 `CORS_ORIGINS`（先填占位，部署完再改）。
3. Vercel 导入仓库，Root Directory 选 `web`，环境变量 `VITE_API_BASE_URL` 填 Render 地址。
4. 回到 Render，把 `CORS_ORIGINS` 改成 Vercel 域名。
5. 访问后端 `/api/health` 预热，再打开前端。

> 免费后端会休眠，首次打开可能要等 30–60 秒；前端会提示“正在连接后端”。

如果在托管平台启用登录，请用同一个 HTTPS 地址提供网页、`/api` 和 `/media`，让浏览器能随请求发送会话 Cookie。

### 数据库结构升级（Alembic）

后端启动时会把所连接的数据库升级到最新结构，然后在空库中加载示例数据。已有项目数据库可在原库上升级，重要数据请在升级前备份。手动检查或升级时，用已经安装后端依赖的 Python 在 `backend` 目录运行：

```sh
python -m alembic current
python -m alembic upgrade head
python -m alembic check
```

这些命令使用 `DATABASE_URL` 指定的数据库，未设置时使用 `backend/mealweek.db`。`current` 显示数据库版本，`upgrade head` 执行已有升级脚本，`check` 检查 ORM 模型与当前数据库结构是否还有待补的迁移。[Alembic 检查命令](https://alembic.sqlalchemy.org/en/latest/autogenerate.html#running-alembic-check-to-test-for-new-upgrade-operations)

</details>

[设计文档](docs/03-系统设计.md) · [优化记录](docs/05-优化记录.md) · [图片来源与许可](docs/图片来源.md)
