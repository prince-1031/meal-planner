# 从菜单预览到购物清单

[本地启动](../README.md#本地运行)后可以浏览 [FastAPI 接口文档](http://127.0.0.1:8000/docs)。下面的地址对应同一份当前菜单。试验覆盖、失效和重建流程时，请使用测试库。

## 关掉预览，原来的菜单还在吗？

在 [menu_service.py](app/services/menu_service.py) 里，生成、采用和确认是三次独立操作。

| 操作 | 从哪里看结果 | 何时改变持久化数据 |
| --- | --- | --- |
| `POST /api/menu/generate` | `seed`、`candidates`、得分和缺价明细 | 读取现有规则和范围内的锁定项。关闭预览即可放弃 |
| `POST /api/menu/apply` | 采用后的 `draft` 菜单 | 先校验日期、锁定项、菜谱和硬约束，成功后才替换当前菜单 |
| `POST /api/menu/confirm` | `confirmed` | 再检查空餐、菜数和硬约束。设置了用餐人数时，每餐至少要有「人数 + 1」道菜，未设置时至少一道 |
| `POST /api/shopping/generate` | `listed` 和新清单 | 按份数汇总主菜和配菜的用料，替换旧清单 |

这里有两种不同的「旧」。旧候选与新锁定项冲突，会被拒绝，原来的清单仍可用。已经采用的菜单又换了菜，原来的清单则会变为 `stale`，导出前要重新确认、生成。只切换锁定标记不会改变用料。

## 三个数字怎么核对

| 例子 | 实际计算 |
| --- | --- |
| 同一种米分别用了 700 g、0.7 kg | 按克相加得到 1400 g，再显示为 1.4 kg。CSV 和纯文本导出也保留小数 |
| 两道菜分别用半个蛋 | 按相同计数单位合并为一个。0.4 个单独汇总会四舍五入为 0，当前算法没有考虑整包装采购 |
| 同一种食材分别按个和克记录 | 两行分开，缺少单个重量就无法换算。按个计价时，按克的那行会出现在估价缺口中 |

[用量汇总](app/domain/aggregator.py)按食材和单位维度分组，跳过「适量」等文字用量。[估价](app/domain/pricing.py)会保留无法计价的原因，整份候选合计后才舍入到分。估价不能直接拿采购清单上取整后的数量反推。

## 调试入口

在 `backend` 目录完成依赖安装后，使用当前虚拟环境执行以下命令。

```sh
python -m pytest -q tests/test_generator.py tests/test_candidate_decisions.py
python -m pytest -q tests/test_shopping.py
```

[测试夹具](tests/conftest.py)给接口测试创建独立的 SQLite 文件。[启动逻辑](app/main.py)默认执行迁移并为新库加载示例数据。开发时默认库为 `backend/mealweek.db`，可设置 `DATABASE_URL`。设置 `AUTO_INIT=0` 会跳过自动初始化。其余变量见[配置读取](app/config.py)与[部署说明](../docs/DEPLOYMENT.md)。
