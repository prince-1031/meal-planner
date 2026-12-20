import { useState } from "react";
import { Carrot, Plus, Trash2 } from "lucide-react";
import { api } from "@/api/client";
import { useAction, useBootstrap } from "@/api/queries";
import type { Ingredient, Zone } from "@/api/types";
import { CarrotArt } from "@/components/FoodArt";
import {
  Badge,
  Button,
  Card,
  Dialog,
  EmptyState,
  Field,
  Input,
  PageHeader,
  Select,
  Spinner,
} from "@/components/ui";

const ZONES: Zone[] = ["蔬菜", "肉蛋", "水产", "主食", "调料", "其他"];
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

export default function IngredientsPage() {
  const { data, isLoading } = useBootstrap();
  const [zone, setZone] = useState<string>("全部");
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: "", zone: "蔬菜" as Zone, unit: "g", price: "" });
  const [target, setTarget] = useState<Ingredient | null>(null);

  const create = useAction(
    () =>
      api.post<Ingredient>("/api/ingredients", {
        name: form.name.trim(),
        zone: form.zone,
        defaultUnit: form.unit,
        price: form.price || null,
      }),
    { success: "食材已添加", onDone: () => setOpen(false) },
  );
  const remove = useAction((id: string) => api.delete<void>(`/api/ingredients/${id}`), {
    success: "食材已删除",
    onDone: () => setTarget(null),
  });

  if (isLoading) return <Spinner label="正在加载食材…" />;

  const rows = (data?.ingredients ?? []).filter((item) =>
    zone === "全部" ? true : item.zone === zone,
  );

  return (
    <div>
      <PageHeader
        eyebrow="Pantry"
        title="食材库"
        description={`共 ${data?.ingredients.length ?? 0} 种食材，被菜谱引用的食材不能删除`}
        actions={
          <Button onClick={() => setOpen(true)}>
            <Plus size={16} /> 新增食材
          </Button>
        }
      />

      <div className="mb-4 flex items-center gap-2">
        <Select value={zone} onChange={(event) => setZone(event.target.value)} className="w-36">
          <option value="全部">全部分区</option>
          {ZONES.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </Select>
        <span className="text-xs text-muted">{rows.length} 条</span>
      </div>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-bg text-left text-xs text-muted">
              <tr>
                <th className="px-4 py-2.5 font-medium">名称</th>
                <th className="hidden px-4 py-2.5 font-medium sm:table-cell">分区</th>
                <th className="px-4 py-2.5 font-medium">默认单位</th>
                <th className="hidden px-4 py-2.5 font-medium sm:table-cell">参考单价</th>
                <th className="px-4 py-2.5" />
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {rows.map((item) => (
                <tr key={item.id} className="hover:bg-bg/60">
                  <td className="px-4 py-2.5 font-medium">{item.name}</td>
                  <td className="hidden px-4 py-2.5 sm:table-cell">
                    <Badge tone="neutral">{item.zone}</Badge>
                  </td>
                  <td className="px-4 py-2.5 text-muted">
                    {UNITS.find((unit) => unit.id === item.defaultUnit)?.label ??
                      item.defaultUnit}
                  </td>
                  <td className="hidden px-4 py-2.5 tabular-nums text-muted sm:table-cell">
                    {item.price ? `¥${item.price}` : "—"}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => setTarget(item)}
                      aria-label={`删除 ${item.name}`}
                    >
                      <Trash2 size={15} />
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {rows.length === 0 && (
          <EmptyState icon={<CarrotArt className="h-9 w-9" />} title="这个分区还没有食材" />
        )}
      </Card>

      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        title="新增食材"
        footer={
          <>
            <Button variant="secondary" onClick={() => setOpen(false)}>
              取消
            </Button>
            <Button onClick={() => create.mutate(undefined)} disabled={create.isPending}>
              {create.isPending ? "保存中…" : "保存"}
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label="名称">
            <Input
              value={form.name}
              onChange={(event) => setForm({ ...form, name: event.target.value })}
              placeholder="例如：秋葵"
            />
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="分区">
              <Select
                value={form.zone}
                onChange={(event) => setForm({ ...form, zone: event.target.value as Zone })}
              >
                {ZONES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="默认单位">
              <Select
                value={form.unit}
                onChange={(event) => setForm({ ...form, unit: event.target.value })}
              >
                {UNITS.map((unit) => (
                  <option key={unit.id} value={unit.id}>
                    {unit.label}
                  </option>
                ))}
              </Select>
            </Field>
          </div>
          <Field label="参考单价（元，可空）">
            <Input
              value={form.price}
              onChange={(event) => setForm({ ...form, price: event.target.value })}
              placeholder="0.02"
            />
          </Field>
        </div>
      </Dialog>

      <Dialog
        open={Boolean(target)}
        onClose={() => setTarget(null)}
        title="删除食材"
        footer={
          <>
            <Button variant="secondary" onClick={() => setTarget(null)}>
              取消
            </Button>
            <Button
              variant="danger"
              onClick={() => target && remove.mutate(target.id)}
              disabled={remove.isPending}
            >
              删除
            </Button>
          </>
        }
      >
        <p className="text-sm text-muted">
          确定删除「{target?.name}」吗？如果它被菜谱引用，后端会拒绝并列出相关菜谱。
        </p>
      </Dialog>
    </div>
  );
}
