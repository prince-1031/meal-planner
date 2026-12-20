import { useEffect, useMemo, useRef, useState } from "react";
import { BookOpen, Check, ChevronRight, Dices, Sparkles } from "lucide-react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { api } from "@/api/client";
import { useAction, useBootstrap } from "@/api/queries";
import type { Recipe, Slot } from "@/api/types";
import { CategoryArt } from "@/components/CategoryArt";
import { ChefCat, SpeechBubble } from "@/components/Doodle";
import {
  Badge,
  Button,
  Card,
  Chip,
  Dialog,
  EmptyState,
  Input,
  PageHeader,
  Segmented,
  Spinner,
  StickyNote,
} from "@/components/ui";
import { eligibleRecipes } from "@/lib/pick";
import { cn } from "@/lib/utils";

const WEEKDAYS = ["周日", "周一", "周二", "周三", "周四", "周五", "周六"];
const SLOT_LABEL: Record<Slot, string> = { lunch: "午餐", dinner: "晚餐" };

const MODES = [
  {
    value: "assist",
    label: "帮忙搭配",
    desc: "按口味、食材和耗时挑三道，点一下就用",
    icon: Sparkles,
  },
  {
    value: "manual",
    label: "自己挑",
    desc: "从菜谱库里慢慢看，可搜索、按分类筛",
    icon: BookOpen,
  },
  {
    value: "draw",
    label: "抽签",
    desc: "抽一支，抽到哪道就吃哪道",
    icon: Dices,
  },
] as const;

type Mode = (typeof MODES)[number]["value"];

function isoToday() {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(
    now.getDate(),
  ).padStart(2, "0")}`;
}

function dayInfo(iso: string) {
  const date = new Date(`${iso}T00:00:00`);
  return {
    weekday: WEEKDAYS[date.getDay()],
    short: `${date.getMonth() + 1}/${date.getDate()}`,
  };
}

export default function PickPage() {
  const { data, isLoading } = useBootstrap();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const targetDate = params.get("date");
  const targetSlot = params.get("slot");

  const menu = data?.menu;
  const recipes = data?.recipes ?? [];
  const members = data?.members ?? [];
  const settings = data?.settings;

  const [mode, setMode] = useState<Mode | null>(null);
  const [slot, setSlot] = useState<Slot>(targetSlot === "lunch" ? "lunch" : "dinner");
  const [activeDate, setActiveDate] = useState<string | null>(targetDate);
  const [targetOpen, setTargetOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("全部");
  const [people, setPeople] = useState(2);
  const [peopleConfirmed, setPeopleConfirmed] = useState(Boolean(targetDate));
  const [fullPrompt, setFullPrompt] = useState<Recipe | null>(null);
  const [suggestionRound, setSuggestionRound] = useState(0);

  const [drawn, setDrawn] = useState<Recipe | null>(null);
  const [rolling, setRolling] = useState(false);
  const timers = useRef<number[]>([]);

  const [placed, setPlaced] = useState<string | null>(null);

  const days = useMemo(() => {
    const unique: string[] = [];
    for (const meal of menu?.meals ?? []) {
      if (!unique.includes(meal.date)) unique.push(meal.date);
    }
    return unique.sort();
  }, [menu]);

  useEffect(() => {
    if (days.length === 0) return;
    setActiveDate((current) => {
      if (current && days.includes(current)) return current;
      return days.includes(isoToday()) ? isoToday() : days[0];
    });
  }, [days]);
  const recipeById = useMemo(
    () => new Map(recipes.map((recipe) => [recipe.id, recipe])),
    [recipes],
  );

  const usedIds = useMemo(
    () =>
      new Set(
        (menu?.meals ?? []).map((meal) => meal.recipeId).filter(Boolean) as string[],
      ),
    [menu],
  );

  const avoidIds = useMemo(
    () => new Set(members.flatMap((member) => member.avoidIds)),
    [members],
  );

  const currentMeal = useMemo(
    () =>
      menu?.meals.find(
        (meal) => meal.date === activeDate && meal.slot === slot,
      ),
    [menu, activeDate, slot],
  );

  const eligible = useMemo(() => {
    if (!activeDate) return [];
    return eligibleRecipes({
      recipes,
      usedIds,
      avoidIds,
      date: activeDate,
      slot,
      settings,
      excludeId: currentMeal?.recipeId ?? undefined,
    });
  }, [recipes, usedIds, avoidIds, activeDate, slot, settings, currentMeal]);

  const suggestions = useMemo(() => {
    if (!activeDate) return [];

    const otherMeal = menu?.meals.find(
      (meal) => meal.date === activeDate && meal.slot !== slot,
    );
    const otherRecipe = otherMeal?.recipeId
      ? recipeById.get(otherMeal.recipeId)
      : undefined;

    const usedIngredients = new Set(
      (menu?.meals ?? [])
        .filter((meal) => !(meal.date === activeDate && meal.slot === slot))
        .flatMap((meal) =>
          meal.recipeId
            ? recipeById.get(meal.recipeId)?.items.map((item) => item.ingredientId) ?? []
            : [],
        ),
    );

    const scored = eligible
      .map((recipe) => {
        const reuse = recipe.items.filter((item) =>
          usedIngredients.has(item.ingredientId),
        ).length;
        let score = reuse * 0.6 - recipe.minutes / 45;
        if (otherRecipe && otherRecipe.category !== recipe.category) score += 2;
        return { recipe, reuse, score };
      })
      .sort((left, right) => right.score - left.score);

    const currentCategories = new Set(
      [currentMeal?.recipeId, ...(currentMeal?.sideIds ?? [])]
        .filter(Boolean)
        .map((id) => recipeById.get(id as string)?.category)
        .filter(Boolean) as string[],
    );

    const pool = (cats: string[]) =>
      scored.filter((entry) => cats.includes(entry.recipe.category));
    const protein = pool(["荤菜", "家常"]);
    const veg = pool(["素菜"]);
    const soup = pool(["汤", "主食"]);

    const picked: typeof scored = [];
    const takeRandom = (candidates: typeof scored) => {
      const left = candidates.filter((entry) => !picked.includes(entry));
      if (left.length === 0) return;
      const window = left.slice(0, 6);
      picked.push(window[Math.floor(Math.random() * window.length)]);
    };

    // 先补这一餐缺的类别：空餐一荤一素一汤，已有荤菜就优先素和汤
    if (currentCategories.size === 0) {
      takeRandom(protein);
      takeRandom(veg);
      takeRandom(soup);
    } else {
      if (!currentCategories.has("荤菜")) {
        takeRandom(protein);
      }
      if (!currentCategories.has("素菜")) takeRandom(veg);
      if (!currentCategories.has("汤") && !currentCategories.has("主食")) {
        takeRandom(soup);
      }
    }

    const rest = scored.filter((entry) => !picked.includes(entry)).slice(0, 15);
    while (picked.length < 3 && rest.length > 0) {
      const index = Math.floor(Math.random() * rest.length);
      picked.push(rest.splice(index, 1)[0]);
    }

    return picked;
  }, [activeDate, slot, eligible, menu, recipeById, currentMeal, suggestionRound]);

  const categories = useMemo(
    () => ["全部", ...Array.from(new Set(recipes.map((recipe) => recipe.category)))],
    [recipes],
  );

  const manualList = useMemo(
    () =>
      eligible.filter(
        (recipe) =>
          (category === "全部" || recipe.category === category) &&
          (search ? recipe.name.includes(search) : true),
      ),
    [eligible, category, search],
  );

  const addDish = useAction(
    ({ recipeId, date, mealSlot }: { recipeId: string; date: string; mealSlot: Slot }) =>
      api.post("/api/menu/dishes/add", { date, slot: mealSlot, recipeId }),
    { success: "已加一道" },
  );

  const removeDish = useAction(
    ({ recipeId, date, mealSlot }: { recipeId: string; date: string; mealSlot: Slot }) =>
      api.post("/api/menu/dishes/remove", { date, slot: mealSlot, recipeId }),
    { success: "已去掉一道" },
  );

  const locked = Boolean(currentMeal?.locked);

  const dishIds = [
    currentMeal?.recipeId,
    ...(currentMeal?.sideIds ?? []),
  ].filter(Boolean) as string[];
  const currentDishes = dishIds
    .map((id) => recipeById.get(id))
    .filter((item): item is Recipe => Boolean(item));
  const mealSize = people + 1;

  const savePeople = useAction(
    (value: number) =>
      api.put("/api/settings", { ...(settings ?? {}), people: value }),
    { success: "人数已记下", onDone: () => setPeopleConfirmed(true) },
  );

  useEffect(() => {
    if (data?.settings?.people) {
      setPeople(data.settings.people);
    }
  }, [data?.settings?.people]);

  function choose(recipe: Recipe) {
    if (!activeDate || locked) return;
    if (currentDishes.length >= mealSize) {
      setFullPrompt(recipe);
      return;
    }
    setPlaced(recipe.name);
    addDish.mutate({ recipeId: recipe.id, date: activeDate, mealSlot: slot });
  }

  function roll() {
    if (eligible.length === 0) return;
    setRolling(true);
    let index = 0;
    const ticker = window.setInterval(() => {
      setDrawn(eligible[index % eligible.length]);
      index += 1;
    }, 70);
    const stop = window.setTimeout(() => {
      window.clearInterval(ticker);
      setDrawn(eligible[Math.floor(Math.random() * eligible.length)]);
      setRolling(false);
    }, 900);
    timers.current.push(ticker, stop);
  }

  useEffect(() => {
    setDrawn(null);
    setRolling(false);
    setSuggestionRound(0);
  }, [activeDate, slot, mode]);

  useEffect(() => {
    if (!placed) return;
    const timer = window.setTimeout(() => setPlaced(null), 4000);
    return () => window.clearTimeout(timer);
  }, [placed]);

  useEffect(
    () => () => {
      timers.current.forEach((timer) => {
        window.clearInterval(timer);
        window.clearTimeout(timer);
      });
    },
    [],
  );

  if (isLoading) return <Spinner label="正在准备选菜…" />;

  if (!menu || days.length === 0 || !activeDate) {
    return (
      <>
        <PageHeader eyebrow="PICK A DISH" title="今晚吃什么？" />
        <EmptyState
          title="还没有菜单"
          description="先去菜单页生成一周的菜单，再回来选菜。"
          action={<Button onClick={() => navigate("/menu")}>去生成菜单</Button>}
        />
      </>
    );
  }

  const activeDay = dayInfo(activeDate);

  const targetPicker = (
    <>
      <div className="flex items-center justify-between gap-3">
        <p className="text-[11px] tracking-[0.16em] text-muted">放进哪一餐</p>
        <Segmented
          className="w-36 shrink-0"
          value={slot}
          onChange={setSlot}
          options={[
            { value: "lunch", label: "午餐" },
            { value: "dinner", label: "晚餐" },
          ]}
        />
      </div>
      <div className="mt-3 flex flex-wrap gap-2">
        {days.map((day) => (
          <Chip
            key={day}
            active={day === activeDate}
            onClick={() => setActiveDate(day)}
          >
            {dayInfo(day).weekday} {dayInfo(day).short}
          </Chip>
        ))}
      </div>
    </>
  );

  // 第一步：几个人吃，决定每餐几道菜
  if (!peopleConfirmed) {
    return (
      <>
        <PageHeader
          eyebrow="STEP 1 · 几个人吃"
          title={
            <>
              几个人<span className="text-accent">吃</span>？
            </>
          }
          description="人数决定每餐几道菜：人数 + 1，之后也可以再改。"
        />

        <div className="mb-4 flex items-end gap-3">
          <ChefCat className="h-28 w-28 shrink-0" />
          <SpeechBubble className="-rotate-1">今天几个人吃呀？</SpeechBubble>
        </div>

        <div className="grid grid-cols-3 gap-3">
          {[2, 3, 4].map((count) => (
            <button
              key={count}
              onClick={() => {
                setPeople(count);
                savePeople.mutate(count);
              }}
              className={cn(
                "rounded-[22px] border p-5 text-center transition-colors",
                people === count
                  ? "border-brand bg-brand text-paper"
                  : "border-line bg-card hover:border-brand-300",
              )}
            >
              <span className="block font-serif text-[32px] font-bold leading-none">
                {count}
              </span>
              <span className="mt-1 block text-[12px]">人</span>
            </button>
          ))}
        </div>

        <Card className="mt-4 p-4">
          <div className="flex items-center justify-between gap-3">
            <span className="text-[12px] text-muted">自定义人数</span>
            <div className="flex items-center gap-2">
              <Button
                variant="secondary"
                size="sm"
                onClick={() => setPeople((value) => Math.max(1, value - 1))}
              >
                −
              </Button>
              <span className="w-8 text-center font-serif text-[18px] font-bold">
                {people}
              </span>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => setPeople((value) => Math.min(8, value + 1))}
              >
                ＋
              </Button>
            </div>
          </div>
          <p className="mt-2 text-[12px] text-muted">
            这一餐会排 <b className="text-ink">{people + 1}</b> 道菜
          </p>
        </Card>

        <Button
          className="mt-4 w-full"
          disabled={savePeople.isPending}
          onClick={() => savePeople.mutate(people)}
        >
          就 {people} 个人，开始选菜
        </Button>
      </>
    );
  }

  // 第二步：先问怎么定这顿饭
  if (!mode) {
    return (
      <>
        <PageHeader
          eyebrow="PICK A DISH"
          title={
            <>
              今晚<span className="text-accent">吃什么</span>？
            </>
          }
          description="先定个方式，再挑这一餐。"
        />

        <button
          onClick={() => setTargetOpen((open) => !open)}
          className="mb-3 flex w-full items-center justify-between rounded-full border border-line bg-paper px-4 py-2.5 text-left text-[12px]"
        >
          <span>
            给{" "}
            <span className="font-medium text-ink">
              {activeDay.weekday} {activeDay.short} · {SLOT_LABEL[slot]}
            </span>{" "}
            选菜
          </span>
          <span className="text-brand-700">{targetOpen ? "收起" : "修改"}</span>
        </button>

        {targetOpen && <Card className="mb-4 p-4">{targetPicker}</Card>}

        <div className="mb-3 flex items-center justify-between">
          <ChefCat pose="cooking" className="h-24 w-24 shrink-0" />
          <StickyNote rotate="rotate-2">先定方式，再看菜</StickyNote>
        </div>

        <div className="space-y-3">
          {MODES.map((item, index) => {
            const Icon = item.icon;
            return (
              <button
                key={item.value}
                onClick={() => setMode(item.value)}
                className="paper-surface flex w-full items-center gap-4 rounded-[24px] border border-line p-5 text-left transition-colors hover:border-brand-300"
              >
                <span className="grid h-14 w-14 shrink-0 place-items-center rounded-full bg-brand-50 text-brand-700">
                  <Icon size={22} strokeWidth={1.6} />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="flex items-center gap-2">
                    <span className="font-serif text-[19px] font-bold">
                      {item.label}
                    </span>
                    {index === 0 && <Badge tone="brand">推荐</Badge>}
                  </span>
                  <span className="mt-1 block text-[12px] leading-relaxed text-muted">
                    {item.desc}
                  </span>
                </span>
                <ChevronRight size={18} className="shrink-0 text-muted" />
              </button>
            );
          })}
        </div>

        <p className="mt-4 text-center text-[11px] text-muted">
          选好后会直接放进 {activeDay.weekday} {SLOT_LABEL[slot]}，随时能换
        </p>
      </>
    );
  }

  const modeMeta = MODES.find((item) => item.value === mode);

  return (
    <>
      <PageHeader
        eyebrow="PICK A DISH"
        title={modeMeta?.label ?? ""}
        description={`放进 ${activeDay.weekday} ${activeDay.short} · ${SLOT_LABEL[slot]}，挑一道就替换`}
        actions={
          <Button variant="secondary" onClick={() => setMode(null)}>
            换一种方式
          </Button>
        }
      />

      <Card className="mb-4 p-4">{targetPicker}</Card>

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <span className="text-[11px] tracking-[0.12em] text-muted">
          这一餐 {currentDishes.length}/{mealSize} 道
        </span>
        {currentDishes.map((dish) => (
          <button
            key={dish.id}
            onClick={() =>
              activeDate &&
              removeDish.mutate({ recipeId: dish.id, date: activeDate, mealSlot: slot })
            }
            className="inline-flex items-center gap-1 rounded-full border border-line bg-paper px-3 py-1.5 text-[12px] transition-colors hover:border-[#DDB3A8]"
          >
            {dish.name}
            <span className="text-muted">×</span>
          </button>
        ))}
        {currentDishes.length >= mealSize && (
          <span className="text-[11px] text-brand-700">
            已满 {mealSize} 道，仍可加，但会超出建议菜数
          </span>
        )}
      </div>

      {locked && (
        <div className="mb-4 rounded-[18px] border border-[#DDB3A8] bg-[#F8EDE8] px-4 py-3 text-[12px] text-danger">
          这一餐已锁定，先去菜单页解锁再换菜。
        </div>
      )}

      {placed && (
        <div className="mb-4 flex items-center gap-2 rounded-full border border-brand-300 bg-brand-50 px-4 py-2 text-[12px] text-brand-800">
          <Check size={14} />
          已把「{placed}」放进 {activeDay.weekday} {SLOT_LABEL[slot]}
          <button
            className="ml-auto shrink-0 underline underline-offset-2"
            onClick={() => navigate("/menu")}
          >
            去看看
          </button>
        </div>
      )}

      {mode === "assist" && (
        <div className="space-y-3">
          <div className="flex items-center justify-between gap-3">
            <p className="text-[12px] text-muted">
              按口味不撞车、食材复用和耗时挑的，不满意就换一批。
            </p>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => setSuggestionRound((round) => round + 1)}
            >
              换一批
            </Button>
          </div>
          {suggestions.length === 0 && (
            <EmptyState title="这一餐没得选了" description="候选都被忌口、重复或时长限制挡掉了。" />
          )}
          {suggestions.map(({ recipe, reuse }) => {
            const reasons: string[] = [];
            if (recipe.minutes <= 20) reasons.push("快手");
            if (reuse > 0) reasons.push(`复用 ${reuse} 种食材`);
            if (reasons.length === 0) reasons.push("换换口味");
            return (
              <button
                key={recipe.id}
                disabled={locked}
                onClick={() => choose(recipe)}
                className="paper-surface flex w-full items-center gap-3 rounded-[22px] border border-line p-4 text-left transition-colors hover:border-brand-300 disabled:opacity-50"
              >
                <span className="grid h-16 w-16 shrink-0 place-items-center rounded-full bg-brand-50">
                  <CategoryArt category={recipe.category} className="h-12 w-12" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block font-serif text-[18px] font-bold leading-tight">
                    {recipe.name}
                  </span>
                  <span className="mt-1 block text-[11px] text-muted">
                    {recipe.category} · 约 {recipe.minutes} 分钟 · {recipe.items.length} 种食材
                  </span>
                  <span className="mt-1.5 flex flex-wrap gap-1">
                    {reasons.map((reason) => (
                      <Badge key={reason} tone="brand">
                        {reason}
                      </Badge>
                    ))}
                  </span>
                </span>
                <span className="shrink-0 text-[11px] text-brand-700">就它</span>
              </button>
            );
          })}
          <p className="text-[11px] text-muted">
            候选已排除忌口、本周用过的菜，以及工作日晚上超时的菜。
          </p>
        </div>
      )}

      {mode === "manual" && (
        <div>
          <Input
            placeholder="搜索菜名…"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
          <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
            {categories.map((item) => (
              <Chip
                key={item}
                active={category === item}
                onClick={() => setCategory(item)}
              >
                {item}
              </Chip>
            ))}
          </div>

          <div className="mt-4 grid grid-cols-2 gap-3">
            {manualList.map((recipe) => (
              <button
                key={recipe.id}
                disabled={locked}
                onClick={() => choose(recipe)}
                className="rounded-[18px] border border-line bg-card p-3 text-left transition-colors hover:border-brand-300 disabled:opacity-50"
              >
                <span className="flex h-24 items-center justify-center rounded-[14px] bg-brand-50/60">
                  <CategoryArt category={recipe.category} className="h-16 w-16" />
                </span>
                <span className="mt-2 block truncate font-serif text-[15px] font-bold">
                  {recipe.name}
                </span>
                <span className="mt-0.5 block text-[11px] text-muted">
                  {recipe.minutes} 分钟 · {recipe.category}
                </span>
              </button>
            ))}
          </div>

          {manualList.length === 0 && (
            <p className="py-10 text-center text-sm text-muted">没有符合条件的菜。</p>
          )}
        </div>
      )}

      {mode === "draw" && (
        <div>
          <div
            className={cn(
              "flex min-h-[260px] flex-col items-center justify-center rounded-[26px] border border-dashed p-6 text-center transition-colors",
              rolling ? "border-brand-300 bg-brand-50/50" : "border-line bg-card",
            )}
          >
            {drawn ? (
              <>
                <CategoryArt category={drawn.category} className="mb-2 h-20 w-20" />
                <p className="font-serif text-[26px] font-bold leading-tight">
                  {drawn.name}
                </p>
                <p className="mt-1 text-[12px] text-muted">
                  {drawn.category} · 约 {drawn.minutes} 分钟 · {drawn.items.length} 种食材
                </p>
              </>
            ) : (
              <>
                <Dices size={40} className="mb-3 text-brand-400" strokeWidth={1.5} />
                <p className="font-serif text-[19px] font-bold">让手气决定</p>
                <p className="mt-1 text-[12px] text-muted">
                  从 {eligible.length} 道合规的菜里抽一道
                </p>
              </>
            )}
          </div>

          <div className="mt-3 flex gap-2">
            <Button
              variant="secondary"
              className="flex-1"
              onClick={roll}
              disabled={rolling || eligible.length === 0 || locked}
            >
              {drawn ? "再抽一次" : "抽一支"}
            </Button>
            <Button
              className="flex-1"
              disabled={!drawn || rolling || locked}
              onClick={() => drawn && choose(drawn)}
            >
              就它了
            </Button>
          </div>
          <p className="mt-3 text-center text-[11px] text-muted">
            已排除忌口、本周用过的菜，以及工作日晚上超时的菜
          </p>
        </div>
      )}

      <Dialog
        open={Boolean(fullPrompt)}
        onClose={() => setFullPrompt(null)}
        title="这一餐已经满了"
        footer={
          <>
            <Button variant="secondary" onClick={() => setFullPrompt(null)}>
              取消
            </Button>
            <Button
              onClick={() => {
                if (!fullPrompt || !activeDate) return;
                setPlaced(fullPrompt.name);
                addDish.mutate({
                  recipeId: fullPrompt.id,
                  date: activeDate,
                  mealSlot: slot,
                });
                setFullPrompt(null);
              }}
            >
              仍然加一道
            </Button>
          </>
        }
      >
        <div className="space-y-2 text-sm leading-relaxed">
          <p>
            这一餐已经有 {mealSize} 道菜（{people} 人 + 1），
            <strong>建议不要再加</strong>，可能会吃不完。
          </p>
          <p className="text-muted">
            想加的是「{fullPrompt?.name}」。确定要加，它会作为配菜放进去；
            也可以取消，先去掉一道再加。
          </p>
        </div>
      </Dialog>
    </>
  );
}
