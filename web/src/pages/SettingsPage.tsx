import { useEffect, useState } from "react";
import { RotateCcw, Save } from "lucide-react";
import { api } from "@/api/client";
import { useAction, useBootstrap } from "@/api/queries";
import type { Settings } from "@/api/types";
import {
  Button,
  Card,
  Dialog,
  Field,
  Input,
  PageHeader,
  Spinner,
} from "@/components/ui";

export default function SettingsPage() {
  const { data, isLoading } = useBootstrap();
  const [form, setForm] = useState<Settings | null>(null);
  const [resetOpen, setResetOpen] = useState(false);

  useEffect(() => {
    if (data?.settings && !form) setForm({ ...data.settings, people: data.settings.people ?? 2 });
  }, [data, form]);

  const save = useAction((payload: Settings) => api.put("/api/settings", payload), {
    success: "设置已保存",
  });
  const reset = useAction(() => api.post("/api/system/reset"), {
    success: "已恢复示例数据",
    onDone: () => setResetOpen(false),
  });

  if (isLoading || !form) return <Spinner label="正在加载设置…" />;

  const weight = (key: string) => Number(form.softWeights?.[key] ?? 1);

  return (
    <div className="max-w-3xl">
      <PageHeader
        eyebrow="Settings"
        title="设置"
        description="改完记得保存；软约束权重越大，排菜时越看重它"
        actions={
          <Button onClick={() => save.mutate(form)} disabled={save.isPending}>
            <Save size={16} /> 保存设置
          </Button>
        }
      />

      <div className="space-y-4">
        <Card className="p-5">
          <h2 className="mb-4 text-sm font-semibold">排菜规则</h2>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 sm:gap-4">
            <Field label="吃饭人数" hint="每餐菜数 = 人数 + 1；用量按 2 人份自动换算">
              <Input
                type="number"
                min={1}
                max={8}
                value={form.people ?? 2}
                onChange={(event) =>
                  setForm({ ...form, people: Number(event.target.value) })
                }
              />
            </Field>
            <Field label="工作日晚上时长上限（分钟）">
              <Input
                type="number"
                min={1}
                value={form.workdayMinuteLimit}
                onChange={(event) =>
                  setForm({ ...form, workdayMinuteLimit: Number(event.target.value) })
                }
              />
            </Field>
            <Field label="生成尝试次数" hint="越大越容易出解，也越慢">
              <Input
                type="number"
                min={10}
                value={form.generator?.attempts ?? 300}
                onChange={(event) =>
                  setForm({
                    ...form,
                    generator: { ...form.generator, attempts: Number(event.target.value) },
                  })
                }
              />
            </Field>
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="mb-1 text-sm font-semibold">软约束权重</h2>
          <p className="mb-4 text-xs text-muted">
            只影响候选排序，不会淘汰结果：权重越大，得分越偏向这一项。
          </p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 sm:gap-4">
            {[
              { key: "budget", label: "预算" },
              { key: "taste", label: "口味多样性" },
              { key: "reuse", label: "食材复用" },
            ].map((item) => (
              <Field key={item.key} label={item.label}>
                <Input
                  type="number"
                  step="0.1"
                  min={0}
                  value={weight(item.key)}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      softWeights: {
                        ...form.softWeights,
                        [item.key]: Number(event.target.value),
                      },
                    })
                  }
                />
              </Field>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="mb-1 text-sm font-semibold">数据</h2>
          <p className="mb-4 text-xs text-muted">
            当前库里有 {data?.recipes.length ?? 0} 道菜、{data?.ingredients.length ?? 0} 种食材、
            {data?.members.length ?? 0} 名成员。
          </p>
          <Button variant="secondary" onClick={() => setResetOpen(true)}>
            <RotateCcw size={16} /> 恢复示例数据
          </Button>
        </Card>
      </div>

      <Dialog
        open={resetOpen}
        onClose={() => setResetOpen(false)}
        title="恢复示例数据"
        footer={
          <>
            <Button variant="secondary" onClick={() => setResetOpen(false)}>
              取消
            </Button>
            <Button
              variant="danger"
              onClick={() => reset.mutate(undefined)}
              disabled={reset.isPending}
            >
              {reset.isPending ? "正在恢复…" : "确认恢复"}
            </Button>
          </>
        }
      >
        <p className="text-sm text-muted">
          会清空当前菜单、清单和方案，并重新写入 100 道示例菜。这个操作不可撤销。
        </p>
      </Dialog>
    </div>
  );
}
