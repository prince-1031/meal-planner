import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { api, ApiError, download } from "@/api/client";
import { useBootstrap } from "@/api/queries";
import type { ShoppingItem, ShoppingList } from "@/api/types";
import { ChefCat } from "@/components/Doodle";
import { BowlArt, BroccoliArt, CarrotArt, EggArt, FishArt, RiceArt } from "@/components/FoodArt";
import {
  Button,
  Card,
  EmptyState,
  Spinner,
} from "@/components/ui";
import { cn } from "@/lib/utils";

const ZONE_ORDER = ["蔬菜", "肉蛋", "水产", "主食", "调料", "其他"];
const ZONE_ART = {
  蔬菜: CarrotArt, 肉蛋: EggArt, 水产: FishArt,
  主食: RiceArt, 调料: BowlArt, 其他: BroccoliArt,
};
const UNIT_LABELS: Record<string, string> = {
  piece: "个", root: "根", bunch: "把", clove: "瓣", slice: "片",
  tbsp: "汤勺", tsp: "茶勺", l: "L",
};
const CHECKS_STORAGE_KEY = "mealweek:shopping-checks:v1";

// 每次重新生成都有新的清单 ID，同一张清单内用食材和单位识别勾选项。
const itemKey = (item: ShoppingItem) => JSON.stringify([
  item.ingredientId, item.unit,
]);

function readChecks(list: ShoppingList): Set<string> {
  try {
    const saved = JSON.parse(localStorage.getItem(CHECKS_STORAGE_KEY) ?? "null");
    if (saved?.listId === list.id && Array.isArray(saved.checked)) {
      const valid = new Set(list.items.map(itemKey));
      const checked = new Set<string>();
      for (const key of saved.checked) {
        if (typeof key !== "string") continue;
        // 旧版勾选键末尾保存了数量，读取时只保留食材和单位。
        try {
          const parts = JSON.parse(key);
          if (!Array.isArray(parts)) continue;
          const normalized = JSON.stringify(parts.slice(0, 2));
          if (valid.has(normalized)) checked.add(normalized);
        } catch {
          // 单个无效键不影响其他已勾选项。
        }
      }
      return checked;
    }
  } catch {
    // 禁用存储、无效缓存和服务端渲染时仍然允许使用清单。
  }
  return new Set();
}

function ShoppingChecklist({ list }: { list: ShoppingList }) {
  const [bought, setBought] = useState(() => readChecks(list));
  const [hideBought, setHideBought] = useState(false);
  const [storageFailed, setStorageFailed] = useState(false);
  useEffect(() => {
    try {
      localStorage.setItem(CHECKS_STORAGE_KEY, JSON.stringify({
        listId: list.id, checked: [...bought],
      }));
      setStorageFailed(false);
    } catch {
      setStorageFailed(true);
    }
  }, [list.id, bought]);

  const groups = useMemo(() => {
    const map = new Map<string, ShoppingItem[]>();
    for (const item of list.items) {
      const zone = item.zone || "其他";
      map.set(zone, [...(map.get(zone) ?? []), item]);
    }
    const rank = (zone: string) => {
      const index = ZONE_ORDER.indexOf(zone);
      return index < 0 ? ZONE_ORDER.length : index;
    };
    return [...map.entries()].sort((a, b) => rank(a[0]) - rank(b[0]));
  }, [list.items]);
  const completed = list.items.filter((item) => bought.has(itemKey(item))).length;
  const remaining = list.items.length - completed;

  return (
    <>
      <Card className="mb-4 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3 text-sm">
          <p role="status" className="font-medium">{remaining === 0 && list.items.length > 0 ? "都买齐了" : `还有 ${remaining} 项要买`}</p>
          <label className="flex cursor-pointer items-center gap-2">
            <input type="checkbox" checked={hideBought} onChange={(event) => setHideBought(event.target.checked)}
              className="h-4 w-4 accent-brand" />
            隐藏已买
          </label>
        </div>
        <progress aria-label="采购完成进度"
          className="mt-3 block h-1.5 w-full appearance-none overflow-hidden rounded-full bg-brand-100/60 [&::-webkit-progress-bar]:bg-transparent [&::-webkit-progress-value]:rounded-full [&::-webkit-progress-value]:bg-brand [&::-moz-progress-bar]:bg-brand"
          value={completed} max={Math.max(1, list.items.length)} />
        {storageFailed && <p role="status" className="mt-2 text-[11px] text-muted">浏览器无法保存进度，离开此页后勾选会丢失。</p>}
      </Card>
      <div className="columns-1 gap-4 md:columns-2">
        {groups.map(([zone, items]) => {
          const ZoneArt = ZONE_ART[zone as keyof typeof ZONE_ART] ?? BroccoliArt;
          const visible = hideBought ? items.filter((item) => !bought.has(itemKey(item))) : items;
          if (visible.length === 0) return null;
          return (
            <Card key={zone} className="mb-4 break-inside-avoid overflow-hidden">
              <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-2.5">
                <h2 className="flex items-center gap-2 font-serif text-[17px] font-bold">
                  <ZoneArt className="h-8 w-8" />
                  {zone}
                </h2>
                <span className="text-xs text-muted">{items.filter((item) => !bought.has(itemKey(item))).length} 项待买</span>
              </div>
              <ul className="divide-y divide-line">
                {visible.map((item) => {
                  const key = itemKey(item);
                  const checked = bought.has(key);
                  return (
                    <li key={key} className="px-4 py-3">
                      <label className="flex cursor-pointer items-center gap-3">
                        <input type="checkbox" checked={checked} aria-label={`${item.name} ${item.amount} ${UNIT_LABELS[item.unit] ?? item.unit}`}
                          onChange={() => setBought((prev) => {
                            const next = new Set(prev);
                            if (next.has(key)) next.delete(key);
                            else next.add(key);
                            return next;
                          })} className="h-5 w-5 shrink-0 rounded border-line accent-brand" />
                        <span className={cn("flex-1 text-sm", checked && "text-muted line-through")}>{item.name}</span>
                        <span className="text-sm font-medium tabular-nums">{item.amount} {UNIT_LABELS[item.unit] ?? item.unit}</span>
                      </label>
                      <details className="ml-8 mt-1 text-[11px] text-muted">
                        <summary className="cursor-pointer">用于 {item.sources.length} 道菜</summary>
                        <p className="mt-1 leading-relaxed">{item.sources.join("、")}</p>
                      </details>
                    </li>
                  );
                })}
              </ul>
            </Card>
          );
        })}
      </div>
    </>
  );
}

export default function ShoppingPage() {
  const { data: bootstrap, isLoading } = useBootstrap();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const shopping = useQuery({
    queryKey: ["shopping"],
    queryFn: () => api.get<ShoppingList | null>("/api/shopping"),
  });

  const generate = useMutation({
    mutationFn: () => api.post<ShoppingList>("/api/shopping/generate"),
    onSuccess: (list) => {
      queryClient.setQueryData(["shopping"], list);
      queryClient.invalidateQueries({ queryKey: ["bootstrap"] });
      toast.success("采购清单已生成");
    },
    onError: (error) => {
      toast.error(error instanceof ApiError ? error.detail : "生成失败");
    },
  });

  if (isLoading || shopping.isLoading) return <Spinner label="正在加载清单…" />;

  const list = shopping.data;
  const menu = bootstrap?.menu;
  const canGenerate = Boolean(menu && menu.state !== "draft");

  return (
    <div>
      <header className="mb-4 grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-3 border-b border-line pb-4 md:mb-5 md:grid-cols-[minmax(0,1fr)_auto_auto] md:gap-x-5">
        <h1 className="font-serif text-[26px] font-bold leading-tight text-ink sm:text-[30px]">采购清单</h1>
        <div aria-hidden="true" className="pointer-events-none relative col-start-2 row-start-1 h-20 w-24">
          <ChefCat className="absolute right-0 top-0 h-20 w-20" />
          <CarrotArt className="absolute bottom-0 left-0 h-9 w-9 -rotate-12" />
        </div>
        {list && (
          <div className="col-start-1 col-end-3 row-start-2 flex flex-wrap items-center gap-2 md:col-start-3 md:col-end-4 md:row-start-1">
            <Button
              variant="secondary"
              disabled={!list || list.state !== "valid"}
              onClick={() => {
                if (!list) return;
                const format = "csv";
                download(
                  `/api/shopping/export?format=${format}`,
                  `采购清单-${menu?.startDate ?? "本周"}.csv`,
                ).catch((error) =>
                  toast.error(error instanceof ApiError ? error.detail : "导出失败"),
                );
              }}
            >
              <Download size={16} /> 导出清单
            </Button>
            {canGenerate ? (
              <Button onClick={() => generate.mutate()} disabled={generate.isPending}>
                <RefreshCw size={16} /> {generate.isPending ? "正在生成…" : "重新生成"}
              </Button>
            ) : (
              <Button onClick={() => navigate("/menu")}>去确认菜单</Button>
            )}
          </div>
        )}
      </header>

      {list?.state === "stale" && (
        <p role="status" className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          {canGenerate ? "菜单已调整，重新生成清单后再采购。" : "菜单已调整，请先确认菜单，再重新生成清单。"}
        </p>
      )}

      {shopping.isError ? (
        <EmptyState title="采购清单加载失败" description="请检查网络连接后重试。"
          action={<Button variant="secondary" onClick={() => shopping.refetch()}>重新加载</Button>} />
      ) : !list ? (
        <EmptyState
          icon={<CarrotArt className="h-9 w-9" />}
          title="还没有采购清单"
          description={canGenerate
            ? "这周的菜单确认好了，可以列采购清单了。"
            : menu ? "先确认本周菜单，再把需要的食材列出来。" : "先安排好这周吃什么，再来列采购清单。"}
          action={canGenerate ? (
            <Button onClick={() => generate.mutate()} disabled={generate.isPending}>
              {generate.isPending ? "正在生成…" : "生成采购清单"}
            </Button>
          ) : (
            <Button onClick={() => navigate("/menu")}>{menu ? "去确认菜单" : "去安排菜单"}</Button>
          )}
        />
      ) : (
        <ShoppingChecklist key={list.id} list={list} />
      )}
    </div>
  );
}
