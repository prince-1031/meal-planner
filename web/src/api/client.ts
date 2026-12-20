const env = (import.meta as ImportMeta & { env?: Record<string, string> }).env;
const BASE = env?.VITE_API_BASE_URL ?? "";

import type { Recipe } from "./types";

let sessionVersion = 0;
const sessionExpiredListeners = new Set<() => void>();

export function advanceSessionVersion() {
  sessionVersion += 1;
}

export function onSessionExpired(listener: () => void) {
  sessionExpiredListeners.add(listener);
  return () => { sessionExpiredListeners.delete(listener); };
}

export class ApiError extends Error {
  status: number;
  code: string;
  hint: string;
  context: Record<string, unknown>;

  constructor(
    status: number,
    payload: { code?: string; message?: string; hint?: string; context?: Record<string, unknown> },
  ) {
    super(payload.message ?? "请求失败");
    this.status = status;
    this.code = payload.code ?? "E_UNKNOWN";
    this.hint = payload.hint ?? "";
    this.context = payload.context ?? {};
  }

  /** 给用户看的完整文案：原因 + 建议。 */
  get detail() {
    return this.hint ? `${this.message}。${this.hint}` : this.message;
  }
}

async function fetchResponse(path: string, init?: RequestInit): Promise<Response> {
  const requestVersion = sessionVersion;
  const headers = new Headers(init?.headers);
  if (init?.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const method = init?.method ?? "GET";
  if (["POST", "PUT", "PATCH", "DELETE"].includes(method.toUpperCase())) {
    headers.set("X-MealWeek-Request", "1");
  }
  let response: Response;
  try {
    response = await fetch(BASE + path, { credentials: "same-origin", ...init, headers });
  } catch (error) {
    if (init?.signal?.aborted) throw error;
    throw new ApiError(0, {
      code: "E_NETWORK",
      message: "无法连接服务器",
      hint: "确认后端已启动；免费实例首次访问可能需要等待 30 秒",
    });
  }

  if (!response.ok) {
    // A request from a prior login may finish after the user has logged in again.
    if (response.status === 401 && !path.startsWith("/api/auth/") && requestVersion === sessionVersion) {
      for (const listener of sessionExpiredListeners) listener();
    }
    let payload: Record<string, unknown> = {};
    try {
      payload = (await response.json())?.error ?? {};
    } catch {
      // 非 JSON 错误体，忽略
    }
    throw new ApiError(response.status, payload as never);
  }
  return response;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetchResponse(path, init);

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export const api = {
  get: <T>(path: string, options?: Pick<RequestInit, "signal" | "cache">) => request<T>(path, options),
  post: <T>(path: string, body?: unknown, options?: Pick<RequestInit, "signal">) =>
    request<T>(path, {
      ...options,
      method: "POST",
      body: body === undefined ? undefined : JSON.stringify(body),
    }),
  put: <T>(path: string, body: unknown) =>
    request<T>(path, { method: "PUT", body: JSON.stringify(body) }),
  delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
};

export const mediaUrl = (path: string) =>
  path.startsWith("http") ? path : BASE + path;

export function uploadRecipeImage(recipeId: string, file: File): Promise<Recipe> {
  const form = new FormData();
  form.append("file", file);
  return request<Recipe>(`/api/recipes/${recipeId}/image`, {
    method: "POST",
    body: form,
  });
}

export async function download(path: string, filename: string) {
  const response = await fetchResponse(path);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
