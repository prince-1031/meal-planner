import { useState } from "react";
import { Archive, Loader2, Trash2 } from "lucide-react";
import { api } from "@/api/client";
import { useAction, useBootstrap } from "@/api/queries";
import type { Plan } from "@/api/types";
import { TomatoArt } from "@/components/FoodArt";
import {
  Button,
  Card,
  Dialog,
  EmptyState,
  Field,
  Input,
  PageHeader,
  Spinner,
} from "@/components/ui";

function formatTime(iso: string) {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString("zh-CN", { hour12: false });
}

export default function PlansPage() {
  const { data, isLoading } = useBootstrap();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [target, setTarget] = useState<Plan | null>(null);

  const save = useAction(
    () => api.post<Plan>("/api/plans", { name: name.trim() }),
    { success: "方案已保存", onDone: () => setOpen(false) },
  );
  const load = useAction((id: string) => api.post(`/api/plans/${id}/load`), {
    success: "方案已载入",
  });
  const remove = useAction((id: string) => api.delete<void>(`/api/plans/${id}`), {
    success: "方案已删除",
    onDone: () => setTarget(null),
  });

  if (isLoading) return <Spinner label="正在加载方案…" />;

  const plans = data?.plans ?? [];
  const hasMenu = Boolean(data?.menu);

  return (
    <div>
      <PageHeader
        eyebrow="Plans"
        title="方案"
        description="把满意的菜单存成快照，随时找回来"
        actions={
          <Button onClick={() => setOpen(true)} disabled={!hasMenu}>
            <Archive size={16} /> 保存当前菜单
          </Button>
        }
      />

      {!hasMenu && (
        <p className="mb-4 rounded-xl bg-bg px-4 py-3 text-xs text-muted">
          当前还没有菜单，先去「本周菜单」生成一份，再回来保存。
        </p>
      )}

      {plans.length === 0 ? (
        <EmptyState
          icon={<TomatoArt className="h-9 w-9" />}
          title="还没有保存的方案"
          description="排出一周满意的菜单后，点右上角保存。"
        />
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {plans.map((plan) => (
            <Card key={plan.id} className="flex flex-col p-4">
              <div className="flex items-start justify-between">
                <h3 className="text-base font-semibold">{plan.name}</h3>
                <button
                  className="rounded p-1 text-muted hover:bg-bg hover:text-danger"
                  onClick={() => setTarget(plan)}
                  aria-label="删除方案"
                >
                  <Trash2 size={15} />
                </button>
              </div>
              <p className="mt-1 text-xs text-muted">{formatTime(plan.savedAt)}</p>
              <div className="mt-4 flex gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => load.mutate(plan.id)}
                  disabled={load.isPending}
                >
                  {load.isPending ? <Loader2 className="animate-spin" size={14} /> : null}
                  载入
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        title="保存方案"
        footer={
          <>
            <Button variant="secondary" onClick={() => setOpen(false)}>
              取消
            </Button>
            <Button onClick={() => save.mutate(undefined)} disabled={!name.trim() || save.isPending}>
              保存
            </Button>
          </>
        }
      >
        <Field label="方案名称" hint="重名会覆盖同名方案">
          <Input
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="例如：第 3 周"
          />
        </Field>
      </Dialog>

      <Dialog
        open={Boolean(target)}
        onClose={() => setTarget(null)}
        title="删除方案"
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
        <p className="text-sm text-muted">确定删除「{target?.name}」吗？</p>
      </Dialog>
    </div>
  );
}
