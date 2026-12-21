import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Lock, LockOpen, RefreshCw } from "lucide-react";
import CandidateScore from "@/components/CandidateScore";
import { api } from "@/api/client";
import { useAction, useBootstrap } from "@/api/queries";
import type { Candidate, GenerateResult, Meal, Recipe } from "@/api/types";
import { BowlArt, BroccoliArt, CarrotArt, EggArt, FishArt, HeroFoodArt, RiceArt, TomatoArt } from "@/components/FoodArt";
import {
  Badge,
  Button,
  Card,
  Dialog,
  EmptyState,
  Field,
  Input,
  Select,
  Spinner,
} from "@/components/ui";
import { cn } from "@/lib/utils";

const WEEKDAYS = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];
const WEEKDAY_ART = [RiceArt, TomatoArt, BroccoliArt, BowlArt, CarrotArt, EggArt, FishArt];
const SLOT_LABEL: Record<string, string> = { lunch: "午餐", dinner: "晚餐" };

function today(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(
    now.getDate(),
  ).padStart(2, "0")}`;
}

function dayLabel(iso: string) {
  const date = new Date(`${iso}T00:00:00`);
  const weekday = date.getDay();
  return {
    weekday: WEEKDAYS[weekday],
    art: WEEKDAY_ART[weekday],
    short: `${date.getMonth() + 1}/${date.getDate()}`,
    isWeekend: weekday === 0 || weekday === 6,
  };
}

function CategoryArt({ category, className }: { category: string; className?: string }) {
  const Art =
    category === "家常"
      ? EggArt
      : category === "荤菜"
        ? FishArt
        : category === "素菜"
          ? BroccoliArt
          : category === "汤"
            ? BowlArt
            : RiceArt;
  return <Art className={className} />;
}

const PICK_MODES = [
  { value: "assist", label: "帮忙搭配" },
  { value: "manual", label: "自己挑" },
  { value: "draw", label: "抽签" },
] as const;

type PickMode = (typeof PICK_MODES)[number]["value"];

const stateBadge = {
  draft: { label: "待确认", tone: "neutral" as const },
  confirmed: { label: "已确认", tone: "blue" as const },
  listed: { label: "已出清单", tone: "brand" as const },
};

export default function MenuPage() {
  const { data, isLoading, isError } = useBootstrap();
  const navigate = useNavigate();
  const [generateOpen, setGenerateOpen] = useState(false);
  const [params, setParams] = useState({ startDate: today(), budget: "", seed: "" });
  const budget = params.budget.trim();
  const invalidBudget = budget !== "" && (!Number.isFinite(Number(budget)) || Number(budget) <= 0);
  const [generated, setGenerated] = useState<GenerateResult | null>(null);
  const [preview, setPreview] = useState<Candidate | null>(null);
  const [replaceTarget, setReplaceTarget] = useState<Meal | null>(null);
  const [search, setSearch] = useState("");

  function changeParams(patch: Partial<typeof params>) {
    setGenerated(null);
    setPreview(null);
    setParams({ ...params, ...patch });
  }

  const generate = useAction(
    () =>
      api.post<GenerateResult>("/api/menu/generate", {
        startDate: params.startDate,
        budget: budget || null,
        attempts: data?.settings.generator?.attempts,
        candidates: data?.settings.generator?.candidates,
        seed: params.seed ? Number(params.seed) : null,
      }),
    { success: "已生成候选菜单", onDone: (result) => setGenerated(result) },
  );

  const apply = useAction(
    (candidate: Candidate) =>
      api.post("/api/menu/apply", {
        startDate: params.startDate,
        meals: candidate.meals,
      }),
    {
      success: "菜单已采用",
      onDone: () => {
        setGenerateOpen(false);
        setGenerated(null);
        setPreview(null);
      },
    },
  );

  const confirm = useAction(() => api.post("/api/menu/confirm"), {
    success: "菜单已确认",
  });

  const toggleLock = useAction(
    (meal: Meal) =>
      api.post("/api/menu/lock", {
        date: meal.date,
        slot: meal.slot,
        locked: !meal.locked,
      }),
  );

  const replace = useAction(
    ({ meal, recipeId }: { meal: Meal; recipeId: string }) =>
      api.post("/api/menu/replace", {
        date: meal.date,
        slot: meal.slot,
        recipeId,
      }),
    {
      success: "已换一道菜",
      onDone: () => {
        setReplaceTarget(null);
        setSearch("");
      },
    },
  );

  const menu = data?.menu;
  const recipes = data?.recipes ?? [];
  const members = data?.members ?? [];
  const settings = data?.settings;

  const [pickMode, setPickMode] = useState<PickMode>("assist");
  const [drawn, setDrawn] = useState<Recipe | null>(null);
  const [rolling, setRolling] = useState(false);
  const [drawRound, setDrawRound] = useState(0);

  const days = useMemo(() => {
    if (!menu) return [];
    const unique: string[] = [];
    for (const meal of menu.meals) if (!unique.includes(meal.date)) unique.push(meal.date);
    return unique.sort();
  }, [menu]);

  const recipeById = useMemo(
    () => new Map(recipes.map((recipe) => [recipe.id, recipe])),
    [recipes],
  );

  const usedIds = useMemo(
    () => new Set(menu?.meals.map((meal) => meal.recipeId).filter(Boolean) as string[]),
    [menu],
  );

  const avoidIds = useMemo(
    () => new Set(members.flatMap((member) => member.avoidIds)),
    [members],
  );

  /** 与服务端一致的预过滤，用来给用户一个“能选什么”的清单。 */
  const replaceCandidates = useMemo(() => {
    if (!replaceTarget) return [];
    const date = new Date(`${replaceTarget.date}T00:00:00`);
    const weekday = date.getDay() >= 1 && date.getDay() <= 5;
    const restricted =
      weekday && replaceTarget.slot === "dinner" && settings
        ? settings.workdayMinuteLimit
        : Infinity;

    return recipes
      .filter((recipe) => recipe.id !== replaceTarget.recipeId)
      .filter((recipe) => !usedIds.has(recipe.id))
      .filter((recipe) => recipe.minutes <= restricted)
      .filter((recipe) => !recipe.items.some((item) => avoidIds.has(item.ingredientId)))
      .filter((recipe) => (search ? recipe.name.includes(search) : true))
      .sort((a, b) => a.minutes - b.minutes);
  }, [replaceTarget, recipes, usedIds, avoidIds, settings, search]);

  /** 帮忙搭配：口味不撞车、食材复用、耗时短的优先。 */
  const suggestions = useMemo(() => {
    if (pickMode !== "assist" || !replaceTarget) return [];

    const otherMeal = menu?.meals.find(
      (meal) => meal.date === replaceTarget.date && meal.slot !== replaceTarget.slot,
    );
    const otherRecipe = otherMeal?.recipeId ? recipeById.get(otherMeal.recipeId) : undefined;

    const usedIngredients = new Set(
      (menu?.meals ?? [])
        .filter(
          (meal) =>
            !(meal.date === replaceTarget.date && meal.slot === replaceTarget.slot),
        )
        .flatMap((meal) =>
          meal.recipeId
            ? recipeById.get(meal.recipeId)?.items.map((item) => item.ingredientId) ?? []
            : [],
        ),
    );

    return [...replaceCandidates]
      .map((recipe) => {
        let score = 0;
        if (otherRecipe && otherRecipe.category !== recipe.category) score += 2;
        score +=
          recipe.items.filter((item) => usedIngredients.has(item.ingredientId)).length * 0.6;
        score -= recipe.minutes / 45;
        return { recipe, score };
      })
      .sort((left, right) => right.score - left.score)
      .slice(0, 3)
      .map((entry) => entry.recipe);
  }, [pickMode, replaceTarget, replaceCandidates, menu, recipeById]);

  /** 抽签：先快速滚动，再停在一道菜上。 */
  useEffect(() => {
    if (!replaceTarget || pickMode !== "draw" || replaceCandidates.length === 0) {
      setDrawn(null);
      setRolling(false);
      return;
    }

    setRolling(true);
    let index = 0;
    const ticker = window.setInterval(() => {
      setDrawn(replaceCandidates[index % replaceCandidates.length]);
      index += 1;
    }, 70);

    const stop = window.setTimeout(() => {
      window.clearInterval(ticker);
      setDrawn(replaceCandidates[Math.floor(Math.random() * replaceCandidates.length)]);
      setRolling(false);
    }, 900);

    return () => {
      window.clearInterval(ticker);
      window.clearTimeout(stop);
    };
  }, [replaceTarget, pickMode, replaceCandidates, drawRound]);

  if (isLoading) return <Spinner label="正在加载菜单…" />;
  if (isError) {
    return <EmptyState title="后端未连接" description="先启动 backend/run.cmd，再刷新页面。" />;
  }

  const requiredDishes = settings?.people ? Math.max(1, Math.trunc(settings.people) + 1) : 1;
  const nextIncompleteMeal = menu?.meals.find((meal) =>
    !meal.recipeId || 1 + (meal.sideIds ?? []).length < requiredDishes,
  );
  const badge = menu ? {
    ...stateBadge[menu.state],
    label: menu.state === "draft" && nextIncompleteMeal ? "待补齐" : stateBadge[menu.state].label,
  } : null;

  const rangeText = (() => {
    if (days.length === 0) return "";
    const start = new Date(`${days[0]}T00:00:00`);
    const end = new Date(`${days[days.length - 1]}T00:00:00`);
    return `${start.getMonth() + 1}月${start.getDate()}日 — ${
      end.getMonth() + 1
    }月${end.getDate()}日`;
  })();

  return (
    <div>
      <header className="mb-4 grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-2 gap-y-3 border-b border-line pb-4 md:mb-5 md:grid-cols-[minmax(0,1fr)_auto_auto] md:gap-x-5">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-serif text-[26px] font-bold leading-tight text-ink sm:text-[30px]">
              本周菜单
            </h1>
            {badge && <Badge tone={badge.tone}>{badge.label}</Badge>}
          </div>
          {menu && (
            <div className="mt-2 flex flex-wrap items-baseline gap-x-4 gap-y-1 text-[13px]">
              {rangeText && <p className="text-ink">{rangeText}</p>}
              <p className="text-muted">点餐格加菜或换菜</p>
            </div>
          )}
        </div>
        {menu && (
          <>
            <HeroFoodArt className="col-start-2 row-start-1 min-[360px]:row-end-3 md:row-end-2" />
            <div className="col-start-1 col-end-3 row-start-2 flex flex-wrap items-center gap-2 min-[360px]:col-end-2 md:col-start-3 md:col-end-4 md:row-start-1">
              <Button variant="secondary" onClick={() => setGenerateOpen(true)}>
                重新生成
              </Button>
              {menu.state === "draft" && (
                nextIncompleteMeal ? (
                  <Button onClick={() => navigate(`/pick?date=${nextIncompleteMeal.date}&slot=${nextIncompleteMeal.slot}`)}>
                    继续安排
                  </Button>
                ) : (
                  <Button onClick={() => confirm.mutate(undefined)} disabled={confirm.isPending}>
                    {confirm.isPending ? "正在确认…" : "确认菜单"}
                  </Button>
                )
              )}
              {menu.state !== "draft" && (
                <Button onClick={() => navigate("/shopping")}>去采购清单</Button>
              )}
            </div>
          </>
        )}
      </header>

      {menu?.state === "draft" && nextIncompleteMeal && (
        <p role="status" className="mb-4 text-[13px] text-muted">
          每餐需要 {requiredDishes} 道菜，还有餐次没排齐。点「继续安排」补菜。
        </p>
      )}

      {!menu ? (
        <EmptyState
          icon={<BowlArt className="h-9 w-9" />}
          title="还没有本周菜单"
          description="先生成一份菜单，再按餐调整。"
          action={
            <Button onClick={() => setGenerateOpen(true)}>
              生成菜单
            </Button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-7">
          {days.map((day) => {
            const info = dayLabel(day);
            const DayArt = info.art;
            const meals = menu.meals.filter((meal) => meal.date === day);
            return (
              <div key={day} className="grid grid-cols-2 gap-2 xl:grid-cols-1">
                <div
                  className={cn(
                    "col-span-2 flex items-center justify-center gap-1 rounded-full border px-2 py-0.5 text-[12px] xl:col-span-1",
                    info.isWeekend
                      ? "border-[#DFC7B4] bg-[#F7EADF] text-[#8A4A2E]"
                      : "border-line bg-paper text-muted",
                  )}
                >
                  <DayArt className="h-7 w-7 shrink-0" />
                  <span className="font-medium">{info.weekday}</span>
                  <span className="tabular-nums">{info.short}</span>
                </div>

                {meals.map((meal) => {
                  const recipe = meal.recipeId ? recipeById.get(meal.recipeId) : undefined;
                  const sideRecipes = (meal.sideIds ?? [])
                    .map((id) => recipeById.get(id))
                    .filter((item): item is Recipe => Boolean(item));
                  return (
                    <Card
                      key={`${meal.date}-${meal.slot}`}
                      className={cn(
                        "group relative min-h-[84px] rounded-[18px] p-3 transition-colors duration-200",
                        recipe
                          ? "cursor-pointer hover:border-brand-300"
                          : "border-dashed bg-card/70 hover:border-brand-300 hover:bg-brand-50/40",
                      )}
                    >
                      <Link
                        to={`/pick?date=${meal.date}&slot=${meal.slot}`}
                        className="absolute inset-0 rounded-[18px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
                        aria-label={`${info.weekday}${SLOT_LABEL[meal.slot]}，${recipe ? `调整${recipe.name}` : "选菜"}`}
                      />
                      <div className="flex items-center justify-between text-[10px] tracking-[0.12em] text-muted">
                        <span>{SLOT_LABEL[meal.slot]}</span>
                        {recipe && (
                          <button
                            type="button"
                            className={cn(
                              "relative z-10 -mr-1 -mt-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-full transition-colors hover:bg-brand-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand disabled:cursor-wait",
                              meal.locked ? "text-brand-700" : "text-muted/70 xl:opacity-0 xl:group-hover:opacity-100 xl:group-focus-within:opacity-100",
                            )}
                            onClick={(event) => {
                              event.stopPropagation();
                              toggleLock.mutate(meal);
                            }}
                            aria-label={meal.locked ? "解锁" : "锁定"}
                            aria-pressed={meal.locked}
                            disabled={toggleLock.isPending}
                          >
                            {meal.locked ? <Lock size={13} /> : <LockOpen size={13} />}
                          </button>
                        )}
                      </div>

                      {recipe ? (
                        <>
                          <p className="mt-1 line-clamp-2 font-serif text-[15px] font-bold leading-snug">
                            {recipe.name}
                          </p>
                          {sideRecipes.map((side) => (
                            <p
                              key={side.id}
                              className="mt-0.5 truncate text-[11px] text-muted"
                            >
                              ＋ {side.name}
                            </p>
                          ))}
                          <p className="mt-1 text-[10px] text-muted">
                            {1 + sideRecipes.length} 道 ·{" "}
                            {Math.max(recipe.minutes, ...sideRecipes.map((side) => side.minutes))} 分钟
                            {meal.locked && " · 已锁"}
                          </p>
                          {menu.state === "draft" && 1 + sideRecipes.length < requiredDishes && (
                            <p className="mt-1 text-[11px] text-[#8A6428]">
                              还差 {requiredDishes - 1 - sideRecipes.length} 道菜
                            </p>
                          )}
                        </>
                      ) : (
                        <p className="mt-3 text-center text-[11px] text-muted">＋ 选一道菜</p>
                      )}
                    </Card>
                  );
                })}
              </div>
            );
          })}
        </div>
      )}

      {/* 生成向导 */}
      <Dialog
        open={generateOpen}
        onClose={() => setGenerateOpen(false)}
        title="生成一周菜单"
        width="max-w-3xl"
        footer={
          <>
            <Button variant="secondary" onClick={() => setGenerateOpen(false)}>
              取消
            </Button>
            <Button
              variant="secondary"
              onClick={() => {
                setGenerated(null);
                setPreview(null);
                generate.mutate(undefined);
              }}
              disabled={generate.isPending || apply.isPending || invalidBudget || !params.startDate}
            >
              <RefreshCw size={15} /> {generated ? "重新生成" : "开始生成"}
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <div className="grid grid-cols-3 gap-3">
            <Field label="起始日期">
              <Input
                type="date"
                disabled={generate.isPending || apply.isPending}
                value={params.startDate}
                onChange={(event) => changeParams({ startDate: event.target.value })}
              />
            </Field>
            <Field label="预算（元，可空）">
              <Input
                placeholder="200"
                inputMode="decimal"
                aria-invalid={invalidBudget}
                disabled={generate.isPending || apply.isPending}
                value={params.budget}
                onChange={(event) => changeParams({ budget: event.target.value })}
              />
              {invalidBudget && <span role="alert" className="text-xs text-red-700">预算请填正数，或留空</span>}
            </Field>
            <Field label="随机种子（可空）">
              <Input
                placeholder="42"
                disabled={generate.isPending || apply.isPending}
                value={params.seed}
                onChange={(event) => changeParams({ seed: event.target.value })}
              />
            </Field>
          </div>

          {!generated && !generate.isPending && (
            <p className="rounded-xl bg-bg px-4 py-3 text-xs text-muted">
              生成会遵守：不吃忌口、一周不重样、工作日晚上不超过
              {settings?.workdayMinuteLimit ?? 30} 分钟。
            </p>
          )}

          {generate.isPending && <Spinner label="正在排菜…" />}

          {generated && (
            <div className="space-y-3">
              <p className="text-xs text-muted">
                种子 {generated.seed} · 共 {generated.candidates.length} 套方案，按综合得分排序
              </p>
              {generated.candidates.map((candidate, index) => (
                <Card key={index} className="p-4">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <p className="text-sm font-medium">
                        方案 {index + 1}
                        <span className="ml-2 text-xs text-muted">得分 {candidate.score}</span>
                      </p>
                    </div>
                    <div className="flex shrink-0 gap-2">
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => setPreview(preview === candidate ? null : candidate)}
                      >
                        {preview === candidate ? "收起" : "查看"}
                      </Button>
                      <Button size="sm" disabled={apply.isPending || generate.isPending} onClick={() => apply.mutate(candidate)}>
                        采用
                      </Button>
                    </div>
                  </div>

                  <CandidateScore candidate={candidate} />
                  {preview === candidate && (
                    <div className="mt-3 grid grid-cols-2 gap-1.5 border-t border-line pt-3 text-[11px] text-muted md:grid-cols-4">
                      {candidate.meals.map((meal) => (
                        <div key={`${meal.date}-${meal.slot}`} className="break-words">
                          {dayLabel(meal.date).short} {SLOT_LABEL[meal.slot]}：
                          <span className="text-ink">
                            {[meal.recipeId, ...meal.sideIds].map((id) => recipeById.get(id)?.name ?? id).join("、")}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </Card>
              ))}
            </div>
          )}
        </div>
      </Dialog>

      {/* 换菜 */}
      <Dialog
        open={Boolean(replaceTarget)}
        onClose={() => setReplaceTarget(null)}
        title={
          replaceTarget
            ? `${dayLabel(replaceTarget.date).weekday} ${SLOT_LABEL[replaceTarget.slot]}`
            : ""
        }
        width="max-w-xl"
      >
        {pickMode === "assist" && (
          <div className="space-y-3">
            <p className="text-[12px] text-muted">
              按口味不撞车、食材复用和耗时挑了三道，点一下就用。
            </p>
            {suggestions.length === 0 && (
              <p className="py-8 text-center text-sm text-muted">
                这一餐没有满足条件的菜。
              </p>
            )}
            {suggestions.map((recipe) => (
              <button
                key={recipe.id}
                onClick={() =>
                  replaceTarget &&
                  replace.mutate({ meal: replaceTarget, recipeId: recipe.id })
                }
                className="flex w-full items-center gap-3 rounded-[20px] border border-line bg-paper p-3 text-left transition-colors hover:border-brand-300"
              >
                <span className="grid h-14 w-14 shrink-0 place-items-center rounded-full bg-brand-50">
                  <CategoryArt category={recipe.category} className="h-11 w-11" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block font-serif text-[16px] font-bold">
                    {recipe.name}
                  </span>
                  <span className="mt-0.5 block text-[11px] text-muted">
                    {recipe.category} · 约 {recipe.minutes} 分钟 · {recipe.items.length} 种食材
                  </span>
                </span>
                <span className="text-[11px] text-brand-700">就它</span>
              </button>
            ))}
            <p className="text-[11px] text-muted">
              候选已排除忌口、已用过的菜，以及工作日晚上超时的菜。
            </p>
          </div>
        )}

        {pickMode === "manual" && (
          <div className="space-y-3">
            <Input
              placeholder="搜索菜名…"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
            <div className="max-h-80 space-y-1 overflow-y-auto">
              {replaceCandidates.length === 0 && (
                <p className="py-8 text-center text-sm text-muted">
                  没有满足条件的菜，换一组筛选条件试试。
                </p>
              )}
              {replaceCandidates.map((recipe) => (
                <button
                  key={recipe.id}
                  className="flex w-full items-center justify-between rounded-xl px-3 py-2 text-left text-sm hover:bg-bg"
                  onClick={() =>
                    replaceTarget &&
                    replace.mutate({ meal: replaceTarget, recipeId: recipe.id })
                  }
                >
                  <span className="font-serif text-[15px] font-bold">{recipe.name}</span>
                  <span className="text-[11px] text-muted">{recipe.minutes} 分钟</span>
                </button>
              ))}
            </div>
            <p className="text-[11px] text-muted">
              列表已按规则预过滤：排除忌口、已用过的菜，以及工作日晚上超时的菜。
            </p>
          </div>
        )}

        {pickMode === "draw" && (
          <div className="space-y-4">
            <div
              className={cn(
                "flex min-h-[176px] flex-col items-center justify-center rounded-[22px] border border-dashed p-5 text-center transition-colors",
                rolling ? "border-brand-300 bg-brand-50/50" : "border-line bg-paper",
              )}
            >
              {drawn ? (
                <>
                  <CategoryArt category={drawn.category} className="mb-2 h-16 w-16" />
                  <p className="font-serif text-[24px] font-bold leading-tight">
                    {drawn.name}
                  </p>
                  <p className="mt-1 text-[12px] text-muted">
                    {drawn.category} · 约 {drawn.minutes} 分钟
                  </p>
                </>
              ) : (
                <p className="text-sm text-muted">这一餐没有可抽的菜</p>
              )}
            </div>
            <div className="flex gap-2">
              <Button
                variant="secondary"
                className="flex-1"
                disabled={rolling || replaceCandidates.length === 0}
                onClick={() => setDrawRound((round) => round + 1)}
              >
                再抽一次
              </Button>
              <Button
                className="flex-1"
                disabled={!drawn || rolling}
                onClick={() =>
                  drawn &&
                  replaceTarget &&
                  replace.mutate({ meal: replaceTarget, recipeId: drawn.id })
                }
              >
                就用这个
              </Button>
            </div>
            <p className="text-center text-[11px] text-muted">
              已排除忌口、已用过的菜，以及工作日晚上超时的菜
            </p>
          </div>
        )}
      </Dialog>
    </div>
  );
}
