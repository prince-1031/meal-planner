import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Eye, EyeOff } from "lucide-react";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { toast } from "sonner";
import App from "@/App";
import { advanceSessionVersion, api, ApiError, onSessionExpired } from "@/api/client";
import { ChefCat } from "@/components/Doodle";
import { BowlArt, TomatoArt } from "@/components/FoodArt";
import { Button, Card, Field, Input, Spinner } from "@/components/ui";

type AuthStatus = {
  enabled: boolean;
  authenticated: boolean;
  username: string | null;
};

function createWorkspaceClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: (failures, error) => failures < 2 && !(error instanceof ApiError && error.status === 401),
        retryDelay: 1500,
        refetchOnWindowFocus: false,
        staleTime: 5_000,
      },
    },
  });
}

function AuthFrame({ children }: { children: ReactNode }) {
  return (
    <main className="paper-texture grid min-h-dvh place-items-center px-4 py-10">
      <Card className="w-full max-w-sm rounded-[26px] px-6 pb-7 pt-5 sm:px-8">
        <div className="relative mx-auto mb-3 flex h-28 w-40 items-center justify-center" aria-hidden="true">
          <div className="absolute inset-x-7 inset-y-2 rounded-[48%_54%_43%_51%] bg-brand-100/65" />
          <ChefCat className="relative h-28 w-28" />
          <TomatoArt className="absolute bottom-1 left-0 h-9 w-9 -rotate-12" />
          <BowlArt className="absolute bottom-2 right-0 h-10 w-10 rotate-6" />
        </div>
        <h1 className="mb-2 text-center font-serif text-[30px] font-bold leading-tight text-ink">一周食单</h1>
        {children}
      </Card>
    </main>
  );
}

function LoginForm({ onLogin, notice, signingOut }: {
  onLogin: (status: AuthStatus) => void;
  notice: string;
  signingOut: boolean;
}) {
  const [showPassword, setShowPassword] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const disabled = pending || signingOut;

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (disabled) return;
    const fields = new FormData(event.currentTarget);
    setError("");
    setPending(true);
    try {
      await api.post<AuthStatus>("/api/auth/login", {
        username: String(fields.get("username") ?? "").trim(),
        password: String(fields.get("password") ?? ""),
      });
      const status = await api.get<AuthStatus>("/api/auth/status", { cache: "no-store" });
      if (status.enabled && !status.authenticated) {
        setError("浏览器未能保存登录状态，请检查站点的 Cookie 设置。");
        return;
      }
      onLogin(status);
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.detail : "登录失败，请稍后重试。");
    } finally {
      setPending(false);
    }
  }

  return (
    <AuthFrame>
      <p className="mb-6 text-center text-sm text-muted">登录后查看菜单和采购清单</p>
      {notice && !error && <p role="status" className="mb-4 rounded-xl bg-brand-50 px-3 py-2 text-sm text-brand-800">{notice}</p>}
      <form className="space-y-4" onSubmit={signIn}>
        <Field label="用户名">
          <Input name="username" autoComplete="username" autoCapitalize="none" spellCheck={false}
            className="text-base" disabled={disabled} required />
        </Field>
        <div className="space-y-1.5">
          <label htmlFor="mealweek-password" className="block text-[11px] tracking-[0.08em] text-muted">密码</label>
          <div className="relative">
            <Input id="mealweek-password" name="password" type={showPassword ? "text" : "password"} autoComplete="current-password"
              className="pr-12 text-base" disabled={disabled} required />
            <button type="button" aria-label={showPassword ? "隐藏密码" : "显示密码"} disabled={disabled}
              className="absolute inset-y-0 right-1 grid w-10 place-items-center rounded-xl text-muted hover:text-ink focus-visible:outline-brand"
              onClick={() => setShowPassword((shown) => !shown)}>
              {showPassword ? <EyeOff size={17} aria-hidden /> : <Eye size={17} aria-hidden />}
            </button>
          </div>
        </div>
        {error && <p role="alert" className="text-sm leading-relaxed text-danger">{error}</p>}
        <Button type="submit" className="h-11 w-full" disabled={disabled}>
          {pending ? "正在登录…" : "登录"}
        </Button>
      </form>
    </AuthFrame>
  );
}

export default function AuthGate() {
  const [status, setStatus] = useState<AuthStatus | null>(null);
  const [workspaceClient, setWorkspaceClient] = useState(createWorkspaceClient);
  const [loadError, setLoadError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [notice, setNotice] = useState("");
  const [signingOut, setSigningOut] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    api.get<AuthStatus>("/api/auth/status", { cache: "no-store", signal: controller.signal })
      .then((next) => {
        if (!controller.signal.aborted) setStatus(next);
      })
      .catch((failure) => {
        if (!controller.signal.aborted) {
          setLoadError(failure instanceof ApiError ? failure.detail : "无法检查登录状态，请重试。");
        }
      });
    return () => controller.abort();
  }, [attempt]);

  useEffect(() => onSessionExpired(() => {
    if (!status?.enabled || !status.authenticated) return;
    advanceSessionVersion();
    toast.dismiss();
    workspaceClient.clear();
    setWorkspaceClient(createWorkspaceClient());
    setNotice("登录已失效，请重新登录。");
    setStatus({ enabled: true, authenticated: false, username: null });
  }), [status, workspaceClient]);

  async function signOut() {
    if (signingOut) return;
    setSigningOut(true);
    try {
      const next = await api.post<AuthStatus>("/api/auth/logout");
      advanceSessionVersion();
      toast.dismiss();
      workspaceClient.clear();
      setWorkspaceClient(createWorkspaceClient());
      setNotice("已退出登录。");
      setStatus(next);
    } catch (failure) {
      toast.error(failure instanceof ApiError ? failure.detail : "退出失败，请稍后重试。");
    } finally {
      setSigningOut(false);
    }
  }

  if (!status) {
    return loadError ? (
      <AuthFrame>
        <p role="alert" className="my-4 text-center text-sm leading-relaxed text-danger">{loadError}</p>
        <Button className="w-full" onClick={() => { setLoadError(""); setAttempt((value) => value + 1); }}>重新连接</Button>
      </AuthFrame>
    ) : <AuthFrame><Spinner label="正在连接…" /></AuthFrame>;
  }

  if (status.enabled && !status.authenticated) {
    return <LoginForm signingOut={signingOut} notice={notice} onLogin={(next) => {
      advanceSessionVersion();
      setNotice("");
      setStatus(next);
    }} />;
  }

  return (
    <QueryClientProvider client={workspaceClient}>
      <App onSignOut={status.enabled ? signOut : undefined} signingOut={signingOut} />
    </QueryClientProvider>
  );
}
