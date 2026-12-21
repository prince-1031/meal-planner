import type { Candidate } from "@/api/types";

const reason = {
  missing_price: "未定价",
  unit_mismatch: "计价单位不同",
  unknown_amount: "用量不明确",
  missing_recipe: "菜谱缺失",
};
const labels = { within: "预算内", over: "已超支", unknown: "无法确认是否超支", unset: "未设预算" };

export default function CandidateScore({ candidate }: { candidate: Candidate }) {
  const { factors, cost, violations } = candidate;
  const incomplete = cost.gaps.length > 0;
  const warning = cost.status === "over" || cost.status === "unknown";

  return (
    <div className="mt-3 space-y-2 text-xs">
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className="text-muted">{incomplete ? "已计价小计" : "食材估价"}</span>
        <strong className="text-base tabular-nums text-ink">¥{cost.subtotal}</strong>
        {cost.budget && <span className="text-muted">预算 ¥{cost.budget}</span>}
        <span className={warning ? "text-amber-800" : "text-muted"}>{labels[cost.status]}</span>
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        {factors.map(({ key, label, score, weight }) => (
          <div key={key}>
            <div className="mb-1 flex justify-between gap-2 text-muted">
              <span>{label} · 权重 {weight}</span>
              <span>{score === null || !weight ? "不计分" : score + " 分"}</span>
            </div>
            {score !== null && weight > 0 && (
              <div className="h-1.5 overflow-hidden rounded-full bg-black/5" aria-hidden="true">
                <div className="h-full rounded-full bg-brand-600" style={{ width: score + "%" }} />
              </div>
            )}
          </div>
        ))}
      </div>
      {violations.length > 0 && <p className="text-muted">{violations.join("；")}</p>}
      {incomplete && (
        <details className="rounded-lg bg-amber-50 px-3 py-2 text-amber-900">
          <summary className="cursor-pointer">未计入的用料（{cost.gaps.length} 项）</summary>
          <ul className="mt-1 space-y-1">
            {cost.gaps.map((gap) => (
              <li key={gap.name + ":" + gap.reason}>{gap.name} · {reason[gap.reason]}</li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
