import { useMemo, useState } from "react";
import { BookOpen, Clock, ImagePlus, MessageCircle, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { api, mediaUrl, uploadRecipeImage } from "@/api/client";
import { useAction, useBootstrap } from "@/api/queries";
import type { Category, Ingredient, Recipe, RecipeItem } from "@/api/types";
import { BowlArt, BroccoliArt, EggArt, FishArt, RiceArt } from "@/components/FoodArt";
import {
  Badge,
  Button,
  Card,
  Chip,
  Dialog,
  EmptyState,
  Field,
  Input,
  PageHeader,
  Select,
  Spinner,
  Textarea,
} from "@/components/ui";
import { cn } from "@/lib/utils";

const CATEGORIES: Category[] = ["家常", "荤菜", "素菜", "汤", "主食"];

const UNITS = [
  { id: "g", label: "g" },
  { id: "kg", label: "kg" },
  { id: "ml", label: "ml" },
  { id: "l", label: "L" },
  { id: "piece", label: "个" },
  { id: "root", label: "根" },
  { id: "bunch", label: "把" },
  { id: "clove", label: "瓣" },
  { id: "slice", label: "片" },
  { id: "tbsp", label: "汤勺" },
  { id: "tsp", label: "茶勺" },
];

const categoryTone: Record<Category, "brand" | "blue" | "warn" | "neutral"> = {
  家常: "brand",
  荤菜: "warn",
  素菜: "blue",
  汤: "neutral",
  主食: "neutral",
};

const categoryArt = {
  家常: EggArt,
  荤菜: FishArt,
  素菜: BroccoliArt,
  汤: BowlArt,
  主食: RiceArt,
} as const;

function CategoryArt({ category }: { category: Category }) {
  const Art = categoryArt[category];
  return <Art className="h-8 w-8" />;
}

type DraftItem = { ingredientId: string; amount: string; unit: string; hint: string };
type Draft = {
  name: string;
  category: Category;
  minutes: number;
  tags: string;
  steps: string;
  items: DraftItem[];
};

function emptyDraft(): Draft {
  return {
    name: "",
    category: "家常",
    minutes: 20,
    tags: "",
    steps: "",
    items: [{ ingredientId: "", amount: "", unit: "g", hint: "" }],
  };
}

function toDraft(recipe: Recipe): Draft {
  return {
    name: recipe.name,
    category: recipe.category,
    minutes: recipe.minutes,
    tags: recipe.tags.join("、"),
    steps: recipe.steps,
    items: recipe.items.map((item) => ({
      ingredientId: item.ingredientId,
      amount: item.amount ?? "",
      unit: item.unit ?? "g",
      hint: item.hint ?? "",
    })),
  };
}

function payloadOf(draft: Draft) {
  return {
    name: draft.name.trim(),
    category: draft.category,
    minutes: Number(draft.minutes),
    tags: draft.tags
      .split(/[、,，\s]+/)
      .map((tag) => tag.trim())
      .filter(Boolean),
    steps: draft.steps.trim(),
    items: draft.items
      .filter((item) => item.ingredientId)
      .map((item) =>
        item.hint
          ? { ingredientId: item.ingredientId, hint: item.hint }
          : { ingredientId: item.ingredientId, amount: item.amount, unit: item.unit },
      ),
  };
}

export default function RecipesPage() {
  const { data, isLoading, isError } = useBootstrap();
  const [params] = useSearchParams();
  const [keyword, setKeyword] = useState(params.get("q") ?? "");
  const [category, setCategory] = useState<string>("全部");
  const [maxMinutes, setMaxMinutes] = useState<string>("");
  const [detail, setDetail] = useState<Recipe | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Recipe | null>(null);
  const [draft, setDraft] = useState<Draft>(emptyDraft());
  const [deleteTarget, setDeleteTarget] = useState<Recipe | null>(null);

  const create = useAction(
    (draft: Draft) => api.post<Recipe>("/api/recipes", payloadOf(draft)),
    {
      success: "菜谱已保存",
      onDone: () => setFormOpen(false),
    },
  );
  const update = useAction(
    ({ id, draft }: { id: string; draft: Draft }) =>
      api.put<Recipe>(`/api/recipes/${id}`, payloadOf(draft)),
    {
      success: "菜谱已更新",
      onDone: () => setFormOpen(false),
    },
  );
  const remove = useAction((id: string) => api.delete<void>(`/api/recipes/${id}`), {
    success: "菜谱已删除",
    onDone: () => setDeleteTarget(null),
  });
  const upload = useAction(
    ({ id, file }: { id: string; file: File }) => uploadRecipeImage(id, file),
    {
      success: "照片已更新",
      onDone: (recipe) => setDetail(recipe),
    },
  );

  const recipes = data?.recipes ?? [];
  const ingredients = data?.ingredients ?? [];

  const filtered = useMemo(() => {
    const key = keyword.trim();
    const limit = Number(maxMinutes) || 0;
    return recipes
      .filter((recipe) => (category === "全部" ? true : recipe.category === category))
      .filter((recipe) => (limit ? recipe.minutes <= limit : true))
      .filter((recipe) => {
        if (!key) return true;
        const inName = recipe.name.includes(key);
        const inIngredient = recipe.items.some((item) =>
          (ingredients.find((ing) => ing.id === item.ingredientId)?.name ?? "").includes(key),
        );
        return inName || inIngredient;
      })
      .sort((a, b) => a.minutes - b.minutes);
  }, [recipes, ingredients, keyword, category, maxMinutes]);

  if (isLoading) return <Spinner label="正在加载菜谱库…" />;
  if (isError) {
    return (
      <EmptyState
        title="后端未连接"
        description="请先在 backend 目录运行 run.cmd，再刷新页面。"
      />
    );
  }

  const openCreate = () => {
    setEditing(null);
    setDraft(emptyDraft());
    setFormOpen(true);
  };

  const openEdit = (recipe: Recipe) => {
    setEditing(recipe);
    setDraft(toDraft(recipe));
    setFormOpen(true);
  };

  const submit = () => {
    if (!draft.name.trim()) return;
    if (payloadOf(draft).items.length === 0) return;
    if (editing) update.mutate({ id: editing.id, draft });
    else create.mutate(draft);
  };

  const busy = create.isPending || update.isPending;

  return (
    <div>
      <PageHeader
        eyebrow="Recipes"
        title="菜谱库"
        description={`共 ${recipes.length} 道菜，按耗时排序`}
        actions={
          <Button onClick={openCreate}>
            <Plus size={16} /> 新建菜谱
          </Button>
        }
      />

      <div className="mb-5 flex flex-wrap items-center gap-2">
        <div className="relative w-full sm:w-64">
          <Search
            size={15}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-muted"
          />
          <Input
            placeholder="搜索菜名或食材…"
            value={keyword}
            onChange={(event) => setKeyword(event.target.value)}
            className="pl-9"
          />
        </div>
        <div className="flex w-full gap-2 overflow-x-auto pb-1 sm:w-auto">
          {["全部", ...CATEGORIES].map((item) => (
            <Chip
              key={item}
              active={category === item}
              onClick={() => setCategory(item)}
            >
              {item}
            </Chip>
          ))}
        </div>
        <Select
          value={maxMinutes}
          onChange={(event) => setMaxMinutes(event.target.value)}
          className="w-36 flex-1 sm:w-36 sm:flex-none"
        >
          <option value="">不限耗时</option>
          <option value="15">≤ 15 分钟</option>
          <option value="30">≤ 30 分钟</option>
          <option value="60">≤ 60 分钟</option>
        </Select>
        <span className="ml-auto text-xs text-muted">{filtered.length} 条结果</span>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          icon={<BroccoliArt className="h-9 w-9" />}
          title="没有匹配的菜谱"
          description="换个关键词，或放宽筛选条件"
          action={<Button variant="secondary" onClick={() => { setKeyword(""); setCategory("全部"); setMaxMinutes(""); }}>清除筛选</Button>}
        />
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((recipe) => (
            <Card
              key={recipe.id}
              className="group cursor-pointer p-3 transition-colors hover:border-brand-300"
              onClick={() => setDetail(recipe)}
            >
              <div className="aspect-[4/3] overflow-hidden rounded-[18px] bg-brand-50/50">
                {recipe.imageUrl ? (
                  <img
                    src={mediaUrl(recipe.imageUrl)}
                    alt={recipe.name}
                    loading="lazy"
                    className="h-full w-full object-cover"
                  />
                ) : (
                  <div className="flex h-full items-center justify-center [&_svg]:h-20 [&_svg]:w-20">
                    <CategoryArt category={recipe.category} />
                  </div>
                )}
              </div>
              <div className="px-1 pt-3">
                <h3 className="truncate font-serif text-[16px] font-bold leading-snug">
                  {recipe.name}
                </h3>
                <div className="mt-1 flex items-center gap-1.5 text-[11px] text-muted">
                  <Clock size={11} />
                  约 {recipe.minutes} 分钟
                  <span className="text-line">·</span>
                  {recipe.items.length} 种食材
                </div>
                <div className="mt-2 flex items-center justify-between gap-2">
                  <div className="flex gap-1 overflow-hidden">
                    {recipe.tags.slice(0, 2).map((tag) => (
                      <span
                        key={tag}
                        className="truncate rounded-full border border-line px-2 py-0.5 text-[10px] text-muted"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                  <Badge tone={categoryTone[recipe.category]}>{recipe.category}</Badge>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* 详情 */}
      <Dialog
        open={Boolean(detail)}
        onClose={() => setDetail(null)}
        title={detail?.name ?? ""}
        width="max-w-2xl"
        footer={
          detail && (
            <>
              <label className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-full border border-line px-3 text-xs text-ink transition-colors hover:bg-brand-50">
                <ImagePlus size={15} />
                {upload.isPending ? "上传中…" : "上传照片"}
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  className="hidden"
                  disabled={upload.isPending}
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    if (file && detail) upload.mutate({ id: detail.id, file });
                    event.target.value = "";
                  }}
                />
              </label>
              <Button
                variant="secondary"
                onClick={() => {
                  setDetail(null);
                  openEdit(detail);
                }}
              >
                <Pencil size={15} /> 编辑
              </Button>
              <Button
                variant="danger"
                onClick={() => {
                  setDetail(null);
                  setDeleteTarget(detail);
                }}
              >
                <Trash2 size={15} /> 删除
              </Button>
            </>
          )
        }
      >
        {detail && (
          <div className="space-y-5">
            {detail.imageUrl && (
              <img
                src={mediaUrl(detail.imageUrl)}
                alt={detail.name}
                className="h-52 w-full rounded-xl object-cover"
              />
            )}
            <div className="flex flex-wrap items-center gap-3 text-sm text-muted">
              <Badge tone={categoryTone[detail.category]}>{detail.category}</Badge>
              <span>{detail.minutes} 分钟</span>
              <span>{detail.tags.join(" · ") || "无标签"}</span>
              <Link to={`/assistant?${new URLSearchParams({ recipe: detail.id })}`}
                className="inline-flex min-h-9 items-center gap-1.5 rounded-full border border-brand-300 bg-brand-50 px-3 text-xs font-medium text-brand-800 transition-colors hover:bg-brand-100 focus-visible:outline-brand">
                <MessageCircle size={15} aria-hidden /> 问小助手
              </Link>
            </div>

            <section>
              <h4 className="mb-2 text-sm font-medium">用料</h4>
              <ul className="divide-y divide-line rounded-xl border border-line">
                {detail.items.map((item) => (
                  <li
                    key={item.ingredientId}
                    className="flex items-center justify-between px-4 py-2.5 text-sm"
                  >
                    <span>
                      {ingredients.find((ing) => ing.id === item.ingredientId)?.name ??
                        item.ingredientId}
                    </span>
                    <span className={cn("tabular-nums", item.hint && "text-muted")}>
                      {item.text}
                    </span>
                  </li>
                ))}
              </ul>
            </section>

            {detail.steps && (
              <section>
                <h4 className="mb-2 text-sm font-medium">做法</h4>
                <p className="whitespace-pre-wrap text-sm leading-relaxed text-muted">
                  {detail.steps}
                </p>
              </section>
            )}
          </div>
        )}
      </Dialog>

      {/* 新建 / 编辑 */}
      <Dialog
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={editing ? "编辑菜谱" : "新建菜谱"}
        width="max-w-3xl"
        footer={
          <>
            <Button variant="secondary" onClick={() => setFormOpen(false)}>
              取消
            </Button>
            <Button onClick={submit} disabled={busy}>
              {busy ? "保存中…" : "保存"}
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <div className="grid grid-cols-3 gap-4">
            <Field label="菜名" className="col-span-2">
              <Input
                value={draft.name}
                onChange={(event) => setDraft({ ...draft, name: event.target.value })}
                placeholder="例如：番茄炒蛋"
              />
            </Field>
            <Field label="耗时（分钟）">
              <Input
                type="number"
                min={1}
                value={draft.minutes}
                onChange={(event) =>
                  setDraft({ ...draft, minutes: Number(event.target.value) })
                }
              />
            </Field>
            <Field label="分类">
              <Select
                value={draft.category}
                onChange={(event) =>
                  setDraft({ ...draft, category: event.target.value as Category })
                }
              >
                {CATEGORIES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="标签" hint="用顿号或逗号分隔" className="col-span-2">
              <Input
                value={draft.tags}
                onChange={(event) => setDraft({ ...draft, tags: event.target.value })}
                placeholder="酸甜、快手"
              />
            </Field>
          </div>

          <section>
            <div className="mb-2 flex items-center justify-between">
              <h4 className="text-sm font-medium">用料</h4>
              <Button
                size="sm"
                variant="secondary"
                onClick={() =>
                  setDraft({
                    ...draft,
                    items: [
                      ...draft.items,
                      { ingredientId: "", amount: "", unit: "g", hint: "" },
                    ],
                  })
                }
              >
                <Plus size={14} /> 添加
              </Button>
            </div>

            <div className="space-y-2">
              {draft.items.map((item, index) => (
                <div key={index} className="flex items-center gap-2">
                  <Select
                    value={item.ingredientId}
                    onChange={(event) => {
                      const ingredient = ingredients.find((ing) => ing.id === event.target.value);
                      const items = [...draft.items];
                      items[index] = {
                        ...item,
                        ingredientId: event.target.value,
                        unit: ingredient?.defaultUnit ?? item.unit,
                      };
                      setDraft({ ...draft, items });
                    }}
                    className="flex-1"
                  >
                    <option value="">选择食材</option>
                    {ingredients.map((ingredient: Ingredient) => (
                      <option key={ingredient.id} value={ingredient.id}>
                        {ingredient.name}（{ingredient.zone}）
                      </option>
                    ))}
                  </Select>

                  <Input
                    className="w-24"
                    placeholder="数量"
                    value={item.amount}
                    disabled={Boolean(item.hint)}
                    onChange={(event) => {
                      const items = [...draft.items];
                      items[index] = { ...item, amount: event.target.value };
                      setDraft({ ...draft, items });
                    }}
                  />

                  <Select
                    className="w-24"
                    value={item.unit}
                    disabled={Boolean(item.hint)}
                    onChange={(event) => {
                      const items = [...draft.items];
                      items[index] = { ...item, unit: event.target.value };
                      setDraft({ ...draft, items });
                    }}
                  >
                    {UNITS.map((unit) => (
                      <option key={unit.id} value={unit.id}>
                        {unit.label}
                      </option>
                    ))}
                  </Select>

                  <Input
                    className="w-24"
                    placeholder="适量"
                    value={item.hint}
                    onChange={(event) => {
                      const items = [...draft.items];
                      items[index] = { ...item, hint: event.target.value };
                      setDraft({ ...draft, items });
                    }}
                  />

                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() =>
                      setDraft({
                        ...draft,
                        items: draft.items.filter((_, i) => i !== index),
                      })
                    }
                    aria-label="删除这一行"
                  >
                    <Trash2 size={15} />
                  </Button>
                </div>
              ))}
            </div>
            <p className="mt-2 text-[11px] text-muted">
              数量留空、在最后一格填「适量 / 少许」即视为提示量，不会进入采购清单。
            </p>
          </section>

          <Field label="做法（可选）">
            <Textarea
              rows={3}
              value={draft.steps}
              onChange={(event) => setDraft({ ...draft, steps: event.target.value })}
              placeholder="简要步骤…"
            />
          </Field>

          {(create.isError || update.isError) && (
            <p className="rounded-lg bg-red-50 px-3 py-2 text-xs text-danger">
              {(create.error as Error)?.message ?? (update.error as Error)?.message}
            </p>
          )}
        </div>
      </Dialog>

      {/* 删除确认 */}
      <Dialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="删除菜谱"
        footer={
          <>
            <Button variant="secondary" onClick={() => setDeleteTarget(null)}>
              取消
            </Button>
            <Button
              variant="danger"
              disabled={remove.isPending}
              onClick={() => deleteTarget && remove.mutate(deleteTarget.id)}
            >
              {remove.isPending ? "删除中…" : "删除"}
            </Button>
          </>
        }
      >
        <p className="text-sm text-muted">
          确定删除「{deleteTarget?.name}」吗？已经生成的采购清单不会受影响。
        </p>
      </Dialog>
    </div>
  );
}
