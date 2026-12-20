import { useState } from "react";
import {
  Archive,
  BookOpen,
  CalendarDays,
  Carrot,
  ChevronRight,
  Dices,
  LogOut,
  MessageCircle,
  Settings,
  ShoppingCart,
  Users,
  UtensilsCrossed,
  X,
} from "lucide-react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useBootstrap } from "@/api/queries";
import { cn } from "@/lib/utils";

const nav = [
  { to: "/pick", label: "选菜", short: "选菜", icon: Dices },
  { to: "/menu", label: "本周菜单", short: "菜单", icon: CalendarDays },
  { to: "/recipes", label: "菜谱库", short: "菜谱", icon: BookOpen },
  { to: "/shopping", label: "采购清单", short: "清单", icon: ShoppingCart },
  { to: "/assistant", label: "小助手", short: "助手", icon: MessageCircle },
  { to: "/plans", label: "方案", short: "方案", icon: Archive },
  { to: "/ingredients", label: "食材", short: "食材", icon: Carrot },
  { to: "/members", label: "成员", short: "成员", icon: Users },
  { to: "/settings", label: "设置", short: "设置", icon: Settings },
];

const bottomNav = nav.slice(0, 5);
const moreNav = nav.slice(5);

function Logo() {
  return (
    <div className="flex items-center gap-2">
      <span className="grid h-9 w-9 place-items-center rounded-full border border-brand-700 bg-brand text-paper">
        <UtensilsCrossed size={16} />
      </span>
      <div>
        <p className="font-serif text-[16px] font-bold leading-none tracking-tight">
          一周食单
        </p>
        <p className="mt-1 text-[9px] tracking-[0.28em] text-muted">MEAL WEEK</p>
      </div>
    </div>
  );
}

export default function AppShell({ onSignOut, signingOut }: { onSignOut?: () => void; signingOut?: boolean }) {
  const { isError } = useBootstrap();
  const location = useLocation();
  const [moreOpen, setMoreOpen] = useState(false);

  return (
    <div className="paper-texture min-h-full">
      <header className="paper-header sticky top-0 z-40 border-b border-line/80">
        <div className="mx-auto flex h-14 max-w-[1100px] items-center gap-6 px-4 md:h-16 md:px-8">
          <NavLink to="/pick" className="shrink-0">
            <Logo />
          </NavLink>

          <nav className="ml-auto hidden items-center gap-1 lg:flex">
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  cn(
                    "whitespace-nowrap rounded-full px-2.5 py-1.5 text-[13px] tracking-wide transition-colors xl:px-3.5",
                    isActive
                      ? "border border-brand bg-brand text-paper"
                      : "border border-transparent text-muted hover:border-line hover:text-ink",
                  )
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="ml-auto flex items-center gap-2 lg:ml-0">
            {isError && (
              <span className="hidden text-[11px] text-danger sm:inline">后端未连接</span>
            )}
            <NavLink
              to="/settings"
              aria-label="设置"
              className="grid h-9 w-9 place-items-center rounded-full border border-line text-muted transition-colors hover:border-brand-300 hover:text-brand-700"
            >
              <Settings size={16} />
            </NavLink>
            {onSignOut && (
              <button type="button" aria-label="退出登录" title="退出登录" disabled={signingOut} onClick={onSignOut}
                className="grid h-9 w-9 shrink-0 place-items-center rounded-full border border-line text-muted transition-colors hover:border-brand-300 hover:text-brand-700 disabled:opacity-60">
                <LogOut size={16} aria-hidden />
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="min-h-[calc(100vh-56px)]">
        <div className="mx-auto max-w-[1100px] px-4 pb-28 pt-5 md:px-8 md:pt-8 lg:pb-14">
          <Outlet />
        </div>
      </main>

      {/* 手机底部：悬浮胶囊 Tab */}
      <nav
        className="fixed inset-x-3 bottom-3 z-40 lg:hidden"
        style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
      >
        <div className="paper-surface mx-auto flex max-w-md items-center justify-between rounded-full border border-line px-2 py-1.5">
          {bottomNav.map((item) => {
            const active = location.pathname === item.to;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={cn(
                  "flex flex-1 flex-col items-center gap-0.5 rounded-full py-1.5 text-[10px] transition-colors",
                  active ? "text-brand-800" : "text-muted",
                )}
              >
                <item.icon size={18} strokeWidth={active ? 2.2 : 1.6} />
                {item.short}
              </NavLink>
            );
          })}
          <button
            onClick={() => setMoreOpen(true)}
            className={cn(
              "flex flex-1 flex-col items-center gap-0.5 py-1.5 text-[10px]",
              moreNav.some((item) => item.to === location.pathname)
                ? "text-brand-800"
                : "text-muted",
            )}
          >
            <ChevronRight size={18} className="rotate-90" strokeWidth={1.6} />
            更多
          </button>
        </div>
      </nav>

      {moreOpen && (
        <div
          className="fixed inset-0 z-50 flex items-end bg-[#2b2a23]/40 backdrop-blur-sm lg:hidden"
          onClick={() => setMoreOpen(false)}
        >
          <div
            className="paper-surface w-full rounded-t-[28px] border border-line px-5 pb-8 pt-3"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="mx-auto mb-4 h-1.5 w-10 rounded-full bg-line" />
            <div className="mb-3 flex items-center justify-between">
              <h2 className="font-serif text-[18px] font-bold">更多</h2>
              <button
                className="rounded-full p-1.5 text-muted hover:bg-brand-50"
                onClick={() => setMoreOpen(false)}
                aria-label="关闭"
              >
                <X size={18} />
              </button>
            </div>
            <div className="space-y-1">
              {moreNav.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMoreOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      "flex items-center gap-3 rounded-2xl border px-3.5 py-3 text-sm",
                      isActive
                        ? "border-brand-300 bg-brand-50 text-brand-800"
                        : "border-transparent text-ink hover:bg-bg",
                    )
                  }
                >
                  <item.icon size={18} className="text-brand-600" />
                  {item.label}
                </NavLink>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
