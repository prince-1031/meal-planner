# 一周食单

选好一周的午餐和晚餐，锁住不想换的那几顿，再把主菜、配菜的用料合成一张按超市分区排列的采购清单。到店后点开任意一项，能查到是哪些菜需要它。

[本地运行](#本地运行) · [排餐实验](docs/05-优化记录.md) · [预算怎么算](docs/SCORING.md) · [部署](docs/DEPLOYMENT.md) · [项目笔记](docs/README.md)

| 锁定用餐安排，局部重排 | 按分区采购，勾选已买食材 |
| :---: | :---: |
| <img src="docs/menu-doodles-mobile.jpg" width="270" alt="手机端每周午餐和晚餐安排"> | <img src="docs/shopping-refined-mobile.jpg" width="270" alt="手机端分区采购清单与食材用量"> |

## 为什么周五晚饭要排在周一午饭前面？

假设手里有 14 道不重复的菜，其中恰好 5 道能在半小时内做好。工作日的 5 顿晚饭都要在半小时内完成。周一午饭如果随手挑走一道快手菜，排到周五晚饭时就只剩慢菜了。

我的做法是**先排可选菜最少的餐次，再按日期显示**。这样工作日的晚饭会先于周一的午饭选菜。同样的 14 道菜，我固定随机种子范围，每个种子只排一次，比较了两种顺序。

| 快手菜数量 | 按日期排满 | 优先安排受限餐次后排满 |
| ---: | ---: | ---: |
| 5 | 192 / 1000 | 1000 / 1000 |
| 7 | 771 / 1000 | 1000 / 1000 |
| 10 | 1000 / 1000 | 1000 / 1000 |

这里测的是单次选菜能否填满这个构造的菜单。实际生成还会尝试多次、去重和评分。快手菜充足时，两种顺序在这个例子里没有差别。[实验代码与限制](docs/05-优化记录.md) · [生成器源码](backend/app/domain/generator.py)

## 试一次临时改菜单

在示例库中新建一周，周一晚餐选「番茄炒蛋」并锁定。这道菜需要 15 分钟。把工作日晚餐上限从 30 分钟改成 10 分钟，再点生成。

这时候换随机种子也没用。系统会指出被锁定的菜与新时限冲突。可以解锁这顿饭，或者恢复原时限保留它。[复现这次冲突](backend/tests/test_generator.py)

还有几个不太显眼、但会影响实际采购的细节。

- **两道菜各用半个鸡蛋。** 先合并再四舍五入，只买一个。700 g 和 0.7 kg 的米合起来显示 1.4 kg，保存后再导出也保留小数。[用量汇总](backend/app/domain/aggregator.py)
- **有油的用量，没有油的单价。** 候选卡列出已知小计和缺价原因。小计低于预算时暂不评预算分，已经超支时仍然提示。[评分规则](docs/SCORING.md)
- **另一个窗口刚锁了午餐。** 采用旧方案前重新检查当前锁定项。冲突时保留当前菜单和清单，避免用旧预览覆盖刚做的修改。[旧方案回归](backend/tests/test_candidate_decisions.py)

网页使用 React、TypeScript 和 TanStack Query。FastAPI 处理请求，排餐和用量计算可以直接在 Python 里运行。默认数据库是 SQLite，也支持 PostgreSQL。做饭助手可选接模型，断开模型不影响排餐和采购。

## 本地运行

准备 Python 3.12+ 与 Node.js 18+。下面两个 PowerShell 窗口都从仓库根目录开始。

**窗口一 · 启动后端**

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\run.cmd
```

[接口文档](http://127.0.0.1:8000/docs) · [健康检查](http://127.0.0.1:8000/api/health)

首次启动会自动建表并写入示例数据（100 道菜、62 种食材、3 名成员），其中 80 道菜附有示例照片，另 20 道使用分类插画。
配图的出处与许可见[图片来源](docs/图片来源.md)。

**窗口二 · 启动前端**

```powershell
cd web
npm ci
npm run dev
```

打开 [localhost:5173](http://localhost:5173)。Vite 将 `/api` 代理到后端。未设置 `MEALWEEK_LOGIN_PASSWORD` 时开发环境直接进入应用，仅限本机使用。手机预览和服务端配置见[运行手册](docs/DEPLOYMENT.md)。

## 测试

在 `backend` 目录运行 `.\.venv\Scripts\python.exe -m pytest`。想单独看上面的例子，可加 `-k "quick_recipe or changed_limit or stale_preview"`。测试使用独立 SQLite 文件。

在 `web` 目录运行 `npm run build` 和 `npm run check:pages`。后者检查缺价提示与各路由首次渲染，浏览器勾选、刷新和导出还需要手动验证。

## 部署

[运行手册](docs/DEPLOYMENT.md)包含手机预览、管理员登录、可选的做饭助手、Compose 与数据库迁移。工作区只有一份当前菜单。清单勾选进度留在当前浏览器，其他设备不会同步。
