// Run with npm run check:pages. This checks the initial render, not browser interactions.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import fs from "node:fs";
import { renderToString } from "react-dom/server";
import { MemoryRouter } from "react-router-dom";
import App from "../src/App";
import CandidateScore from "../src/components/CandidateScore";
import assert from "node:assert/strict";

const incompleteQuote = renderToString(
  <CandidateScore candidate={{
    score: 50, meals: [], violations: [],
    cost: {
      subtotal: "5.00", budget: "20.00", status: "unknown",
      gaps: [{ name: "油", reason: "missing_price" }],
    },
    factors: [{ key: "budget", label: "预算", weight: 1, score: null }],
  }} />,
);
for (const label of ["已计价小计", "5.00", "无法确认是否超支", "未定价", "不计分"]) {
  assert.ok(incompleteQuote.includes(label), label);
}
assert.ok(!incompleteQuote.includes("预算内"));

const recipeA = {
  id: "r1",
  name: "番茄炒蛋",
  category: "家常",
  minutes: 15,
  tags: ["酸甜", "快手"],
  steps: "炒。",
  items: [
    { ingredientId: "i_egg", amount: "3", unit: "piece", hint: null, text: "3 个" },
  ],
};

const recipeB = {
  id: "r2",
  name: "可乐鸡翅",
  category: "荤菜",
  minutes: 30,
  tags: ["咸甜"],
  steps: "焖。",
  items: [
    { ingredientId: "i_wing", amount: "500", unit: "g", hint: null, text: "500 g" },
  ],
};

const recipeC = {
  id: "r3",
  name: "土豆炖牛肉",
  category: "荤菜",
  minutes: 60,
  tags: ["咸香"],
  steps: "炖。",
  items: [
    { ingredientId: "i_egg", amount: "1", unit: "piece", hint: null, text: "1 个" },
  ],
};

const days = [
  "2026-10-19",
  "2026-10-20",
  "2026-10-21",
  "2026-10-22",
  "2026-10-23",
  "2026-10-24",
  "2026-10-25",
];

const plan = [
  ["r1", "r2"],
  ["r2", "r3"],
  ["r3", "r1"],
  ["r1", "r2"],
  ["r2", "r3"],
  ["r3", "r1"],
  ["r1", "r2"],
];

const meals = days.flatMap((date, index) => [
  { date, slot: "lunch", recipeId: plan[index][0], locked: index === 0 },
  { date, slot: "dinner", recipeId: plan[index][1], locked: false },
]);

const bootstrap = {
  recipes: [recipeA, recipeB, recipeC],
  ingredients: [
    { id: "i_egg", name: "鸡蛋", zone: "肉蛋", defaultUnit: "piece", price: "1.2" },
    { id: "i_wing", name: "鸡翅中", zone: "肉蛋", defaultUnit: "g", price: "0.03" },
  ],
  members: [{ id: "m1", name: "小李", avoidIds: ["i_wing"] }],
  menu: { id: "m1", startDate: "2026-10-19", state: "draft", meals },
  settings: {
    workdayMinuteLimit: 30,
    restrictedSlots: ["Mon-Fri:dinner"],
    softWeights: { budget: 1, taste: 1, reuse: 1 },
    generator: { attempts: 300, candidates: 3 },
  },
  plans: [{ id: "p1", name: "第 3 周", savedAt: "2026-10-20T10:00:00Z" }],
};

const shopping = {
  id: "l1",
  menuId: "m1",
  state: "valid",
  items: [
    {
      ingredientId: "i_egg",
      name: "鸡蛋",
      zone: "肉蛋",
      amount: "6",
      unit: "个",
      sources: ["番茄炒蛋"],
    },
  ],
};

const routes = {
  "/pick": "几个人吃？",
  "/menu": "本周菜单",
  "/assistant": "食单小助手",
  "/recipes": "菜谱库",
  "/shopping": "采购清单",
  "/plans": "方案",
  "/ingredients": "食材库",
  "/members": "成员与忌口",
  "/settings": "设置",
};

let failed = 0;
const rendered = new Map<string, string>();

for (const [route, expected] of Object.entries(routes)) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  queryClient.setQueryData(["bootstrap"], bootstrap);
  queryClient.setQueryData(["shopping"], shopping);

  try {
    const html = renderToString(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={[route]}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>,
    );
    if (!html.includes("一周食单")) {
      throw new Error("页面没有渲染出应用外壳");
    }
    const heading = html.match(/<h1\b[^>]*>([\s\S]*?)<\/h1>/)?.[1]
      .replace(/<[^>]*>/g, "").trim();
    if (heading !== expected) {
      throw new Error('预期标题「' + expected + '」，实际为「' + (heading ?? '无标题') + '」');
    }
    rendered.set(route, html);
    console.log(`OK   ${route}  (${html.length} 字符)`);
  } catch (error) {
    failed += 1;
    console.error(`FAIL ${route}:`, error instanceof Error ? error.message : error);
  }
}

if (failed > 0) {
  console.error(`\n${failed} 个页面渲染失败`);
  process.exit(1);
}
console.log(rendered.size + " 个页面的标题与路由匹配。");

// 静态预览需已有构建产物，默认只做断言，避免覆盖本机预览。
if (process.env.WRITE_PREVIEW !== "1") process.exit(0);
try {
  const asset = fs
    .readdirSync("dist/assets")
    .find((name) => name.endsWith(".css"));
  const menuHtml = rendered.get("/menu");
  if (asset && menuHtml) {
    // 静态预览可直接用 file:// 打开，纸纹也需要内联。
    const paper = fs.readFileSync("public/textures/paper-fiber-v1.jpg").toString("base64");
    const css = fs.readFileSync(`dist/assets/${asset}`, "utf8")
      .replaceAll("/textures/paper-fiber-v1.jpg", `data:image/jpeg;base64,${paper}`);
    const doc = `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
<title>一周食单 · 静态预览</title>
<style>${css}</style>
</head>
<body><div id="root">${menuHtml}</div></body>
</html>`;
    fs.writeFileSync("preview.html", doc);
    console.log(
      `静态预览：web/preview.html（${Math.round(doc.length / 1024)} KB，CSS 已内联）`,
    );

    const escapeAttr = (value: string) =>
      value.replace(/&/g, "&amp;").replace(/"/g, "&quot;");
    const mobile = `<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8" /><title>一周食单 · 移动端预览</title></head>
<body style="margin:0;min-height:100vh;display:grid;place-items:center;background:#EEF3EE;font-family:system-ui,sans-serif">
  <div style="text-align:center">
    <p style="margin:0 0 12px;font-size:13px;color:#5F7A6A">移动端预览（390 × 844）</p>
    <iframe title="mobile preview" srcdoc="${escapeAttr(doc)}" style="width:390px;height:844px;border:0;border-radius:28px;box-shadow:0 24px 60px -24px rgba(13,70,48,.4);background:#fff"></iframe>
  </div>
</body>
</html>`;
    fs.writeFileSync("preview-mobile.html", mobile);
    console.log("移动端预览：web/preview-mobile.html（390px 宽，内容内联）");
  }
} catch (error) {
  console.warn("预览生成失败：", error instanceof Error ? error.message : error);
}
