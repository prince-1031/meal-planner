import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { api, ApiError } from "@/api/client";
import type { Bootstrap } from "@/api/types";

export function useBootstrap() {
  return useQuery({
    queryKey: ["bootstrap"],
    queryFn: () => api.get<Bootstrap>("/api/bootstrap"),
  });
}

export function useRefresh() {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: ["bootstrap"] });
}

/** 所有写操作的统一封装：成功后刷新首屏数据，失败时弹出「原因 + 建议」。 */
export function useAction<TArgs, TResult>(
  action: (args: TArgs) => Promise<TResult>,
  options?: { success?: string; onDone?: (result: TResult) => void },
) {
  const refresh = useRefresh();

  return useMutation({
    mutationFn: action,
    onSuccess: (result) => {
      refresh();
      if (options?.success) toast.success(options.success);
      options?.onDone?.(result);
    },
    onError: (error) => {
      const message =
        error instanceof ApiError ? error.detail : "操作失败，请稍后重试";
      toast.error(message);
    },
  });
}
