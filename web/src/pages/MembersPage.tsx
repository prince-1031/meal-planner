import { useState } from "react";
import { Pencil, Plus, Trash2, Users } from "lucide-react";
import { api } from "@/api/client";
import { useAction, useBootstrap } from "@/api/queries";
import type { Member } from "@/api/types";
import { EggArt } from "@/components/FoodArt";
import {
  Badge,
  Button,
  Card,
  Dialog,
  EmptyState,
  Field,
  Input,
  PageHeader,
  Spinner,
} from "@/components/ui";

export default function MembersPage() {
  const { data, isLoading } = useBootstrap();
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Member | null>(null);
  const [name, setName] = useState("");
  const [avoidIds, setAvoidIds] = useState<string[]>([]);
  const [target, setTarget] = useState<Member | null>(null);

  const save = useAction(
    () =>
      editing
        ? api.put<Member>(`/api/members/${editing.id}`, { name: name.trim(), avoidIds })
        : api.post<Member>("/api/members", { name: name.trim(), avoidIds }),
    { success: "成员已保存", onDone: () => setOpen(false) },
  );
  const remove = useAction((id: string) => api.delete<void>(`/api/members/${id}`), {
    success: "成员已删除",
    onDone: () => setTarget(null),
  });

  if (isLoading) return <Spinner label="正在加载成员…" />;

  const ingredients = data?.ingredients ?? [];
  const members = data?.members ?? [];

  const openCreate = () => {
    setEditing(null);
    setName("");
    setAvoidIds([]);
    setOpen(true);
  };

  const openEdit = (member: Member) => {
    setEditing(member);
    setName(member.name);
    setAvoidIds(member.avoidIds);
    setOpen(true);
  };

  const nameOf = (ingredientId: string) =>
    ingredients.find((item) => item.id === ingredientId)?.name ?? ingredientId;

  return (
    <div>
      <PageHeader
        eyebrow="Members"
        title="成员与忌口"
        description="排菜时会自动避开所有人的忌口食材"
        actions={
          <Button onClick={openCreate}>
            <Plus size={16} /> 新增成员
          </Button>
        }
      />

      {members.length === 0 ? (
        <EmptyState icon={<EggArt className="h-9 w-9" />} title="还没有成员" description="添加家庭成员后，排菜会自动避开他们的忌口" />
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
          {members.map((member) => (
            <Card key={member.id} className="p-4">
              <div className="flex items-start justify-between">
                <h3 className="text-base font-semibold">{member.name}</h3>
                <div className="flex gap-1">
                  <Button size="sm" variant="ghost" onClick={() => openEdit(member)}>
                    <Pencil size={15} />
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setTarget(member)}>
                    <Trash2 size={15} />
                  </Button>
                </div>
              </div>
              <p className="mt-1 text-xs text-muted">忌口 {member.avoidIds.length} 项</p>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {member.avoidIds.length === 0 ? (
                  <span className="text-xs text-muted">无忌口</span>
                ) : (
                  member.avoidIds.map((id) => (
                    <Badge key={id} tone="warn">
                      {nameOf(id)}
                    </Badge>
                  ))
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Dialog
        open={open}
        onClose={() => setOpen(false)}
        title={editing ? "编辑成员" : "新增成员"}
        width="max-w-lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => setOpen(false)}>
              取消
            </Button>
            <Button onClick={() => save.mutate(undefined)} disabled={save.isPending}>
              {save.isPending ? "保存中…" : "保存"}
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <Field label="姓名">
            <Input value={name} onChange={(event) => setName(event.target.value)} />
          </Field>

          <section>
            <p className="mb-2 text-xs font-medium text-muted">忌口食材（可多选）</p>
            <div className="max-h-64 space-y-3 overflow-y-auto rounded-xl border border-line p-3">
              {["蔬菜", "肉蛋", "水产", "主食", "调料", "其他"].map((zone) => {
                const items = ingredients.filter((item) => item.zone === zone);
                if (items.length === 0) return null;
                return (
                  <div key={zone}>
                    <p className="mb-1.5 text-[11px] text-muted">{zone}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {items.map((item) => {
                        const checked = avoidIds.includes(item.id);
                        return (
                          <button
                            key={item.id}
                            type="button"
                            onClick={() =>
                              setAvoidIds((prev) =>
                                checked
                                  ? prev.filter((id) => id !== item.id)
                                  : [...prev, item.id],
                              )
                            }
                            className={
                              checked
                                ? "rounded-full border border-warn bg-amber-50 px-2.5 py-1 text-xs text-amber-700"
                                : "rounded-full border border-line px-2.5 py-1 text-xs text-muted hover:border-muted"
                            }
                          >
                            {item.name}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </div>
          </section>
        </div>
      </Dialog>

      <Dialog
        open={Boolean(target)}
        onClose={() => setTarget(null)}
        title="删除成员"
        footer={
          <>
            <Button variant="secondary" onClick={() => setTarget(null)}>
              取消
            </Button>
            <Button variant="danger" onClick={() => target && remove.mutate(target.id)}>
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
