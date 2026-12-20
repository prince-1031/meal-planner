import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { ArrowUpRight, LoaderCircle, MessageCircle, Plus, RotateCcw, Send } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { api, ApiError } from "@/api/client";
import { useBootstrap } from "@/api/queries";
import { ChefCat } from "@/components/Doodle";
import { BowlArt, CarrotArt } from "@/components/FoodArt";
import { Button, Card, Select, Textarea } from "@/components/ui";

const QUESTION_LIMIT = 500;
const HISTORY_LIMIT = 6;
const HISTORY_MESSAGE_LIMIT = 1200;

interface RecipeReference {
  id: string;
  name: string;
}

interface AssistantReply {
  answer: string;
  mode: "local" | "model";
  relatedRecipes: RecipeReference[];
  sources: { label: string; url: string }[];
}

interface HistoryMessage {
  role: "user" | "assistant";
  content: string;
}

interface Turn {
  question: string;
  recipe: RecipeReference | null;
  reply?: AssistantReply;
  error?: string;
}

function safeSourceUrl(value: string) {
  try {
    const url = new URL(value);
    return (url.protocol === "https:" || url.protocol === "http:") && !url.username && !url.password
      ? url.href
      : null;
  } catch {
    return null;
  }
}

function truncateHistoryMessage(content: string) {
  return Array.from(content).slice(0, HISTORY_MESSAGE_LIMIT).join("");
}

function Answer({ reply }: { reply: AssistantReply }) {
  const sources = reply.sources.flatMap((source) => {
    const href = safeSourceUrl(source.url);
    return href ? [{ label: source.label, href }] : [];
  });

  return (
    <div className="min-w-0 max-w-[44rem] rounded-[20px] rounded-tl-sm border border-line bg-paper px-4 py-3.5 sm:px-5">
      <p className="mb-2 text-xs font-medium text-brand-700">
        {reply.mode === "model" ? "AI 回答" : "本地建议"}
      </p>
      <p className="whitespace-pre-wrap text-[14px] leading-relaxed text-ink [overflow-wrap:anywhere]">{reply.answer}</p>
      {(reply.relatedRecipes.length > 0 || sources.length > 0) && (
        <div className="mt-4 space-y-3 border-t border-line pt-3 text-xs">
          {reply.relatedRecipes.length > 0 && (
            <div>
              <p className="mb-1.5 font-medium text-muted">相关菜谱</p>
              <ul className="flex flex-wrap gap-1.5">
                {reply.relatedRecipes.map((recipe) => (
                  <li key={recipe.id}>
                    <Link to={`/recipes?${new URLSearchParams({ q: recipe.name })}`}
                      className="inline-flex min-h-8 max-w-full items-center gap-1 rounded-full border border-brand-200 bg-brand-50 px-2.5 font-medium text-brand-800 [overflow-wrap:anywhere] hover:bg-brand-100">
                      {recipe.name}<ArrowUpRight size={12} className="shrink-0" aria-hidden />
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {sources.length > 0 && (
            <div>
              <p className="mb-1 font-medium text-muted">参考来源</p>
              <ul className="flex flex-wrap gap-x-4 gap-y-1.5">
                {sources.map((source, index) => (
                  <li key={`${source.href}-${index}`}>
                    <a href={source.href} target="_blank" rel="noopener noreferrer"
                      className="inline-flex max-w-full items-center gap-1 text-brand-800 underline decoration-brand-300 underline-offset-2 [overflow-wrap:anywhere]">
                      {source.label}<ArrowUpRight size={12} className="shrink-0" aria-hidden />
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function AssistantPage() {
  const { data, isLoading, isError } = useBootstrap();
  const [params, setParams] = useSearchParams();
  const [draft, setDraft] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [pending, setPending] = useState(false);
  const activeRequest = useRef<AbortController | null>(null);
  const conversationEnd = useRef<HTMLDivElement>(null);

  const requestedRecipeId = params.get("recipe") ?? "";
  const selectedRecipe = data?.recipes.find((recipe) => recipe.id === requestedRecipeId);
  const recipeOptions = useMemo(() => (data?.recipes ?? []).map((recipe) => (
    <option key={recipe.id} value={recipe.id}>{recipe.name}</option>
  )), [data?.recipes]);
  const loadingRecipe = Boolean(requestedRecipeId) && isLoading;
  const quickPrompts = selectedRecipe
    ? ["这道菜能不能吃？", "这道菜搭配什么好？"]
    : ["隔夜菜能不能吃？", "今晚搭配什么好？"];

  useEffect(() => () => activeRequest.current?.abort(), []);
  useEffect(() => {
    if (turns.length) conversationEnd.current?.scrollIntoView({ block: "nearest" });
  }, [turns, pending]);

  function selectRecipe(recipeId: string) {
    const next = new URLSearchParams(params);
    if (recipeId) next.set("recipe", recipeId);
    else next.delete("recipe");
    setParams(next, { replace: true });
  }

  async function send(question: string, retry?: Turn) {
    const text = question.trim();
    if (!text || text.length > QUESTION_LIMIT || activeRequest.current || loadingRecipe) return;

    const recipe = retry ? retry.recipe : selectedRecipe
      ? { id: selectedRecipe.id, name: selectedRecipe.name }
      : null;
    const history: HistoryMessage[] = turns.flatMap((turn): HistoryMessage[] => turn.reply ? [
      { role: "user", content: truncateHistoryMessage(turn.recipe ? `关于「${turn.recipe.name}」：${turn.question}` : turn.question) },
      { role: "assistant", content: truncateHistoryMessage(turn.reply.answer) },
    ] : []).slice(-HISTORY_LIMIT);
    const controller = new AbortController();
    activeRequest.current = controller;
    setPending(true);
    if (!retry) setDraft("");
    const turn: Turn = { question: text, recipe };
    setTurns((items) => [...(retry ? items.slice(0, -1) : items), turn]);

    try {
      const reply = await api.post<AssistantReply>("/api/assistant/ask", {
        question: text,
        recipeId: recipe?.id,
        history,
      }, { signal: controller.signal });
      if (!controller.signal.aborted) {
        setTurns((items) => [...items.slice(0, -1), { ...turn, reply }]);
      }
    } catch (failure) {
      if (!controller.signal.aborted) {
        const error = failure instanceof ApiError ? failure.detail : "暂时没有收到回答，请重试。";
        setTurns((items) => [...items.slice(0, -1), { ...turn, error }]);
      }
    } finally {
      if (!controller.signal.aborted) {
        activeRequest.current = null;
        setPending(false);
      }
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void send(draft);
  }

  return (
    <section className="mx-auto max-w-3xl">
      <header className="mb-4 flex min-h-20 items-center justify-between gap-3 sm:mb-5">
        <div>
          <h1 className="font-serif text-[28px] font-bold leading-tight text-ink sm:text-[34px]">食单小助手</h1>
          <p className="mt-2 text-sm leading-relaxed text-muted">查食材、想搭配，都可以问。</p>
        </div>
        <div className="relative h-20 w-28 shrink-0 sm:h-24 sm:w-36" aria-hidden="true">
          <ChefCat pose="cooking" className="absolute inset-y-0 left-3 h-20 w-20 sm:left-6 sm:h-24 sm:w-24" />
          <CarrotArt className="absolute bottom-1 left-0 h-8 w-8 -rotate-12 sm:h-9 sm:w-9" />
          <BowlArt className="absolute bottom-1 right-1 h-8 w-8 rotate-6 sm:h-10 sm:w-10" />
        </div>
      </header>

      <Card className="overflow-hidden rounded-[24px]">
        <div className="flex flex-wrap items-end justify-between gap-2.5 border-b border-line px-4 py-3.5 sm:px-6">
          <div className="min-w-0 flex-1 sm:flex-none">
            <label htmlFor="assistant-recipe" className="mb-1 block text-xs font-medium text-muted">关联菜谱</label>
            <Select id="assistant-recipe" className="h-10 max-w-56 text-base sm:text-sm" value={requestedRecipeId}
              disabled={pending || isLoading || isError} onChange={(event) => selectRecipe(event.target.value)}>
              <option value="">不限菜谱</option>
              {requestedRecipeId && !selectedRecipe && (
                <option value={requestedRecipeId}>{loadingRecipe ? "正在载入菜谱…" : "未找到关联菜谱"}</option>
              )}
              {recipeOptions}
            </Select>
          </div>
          {turns.length > 0 && (
            <Button type="button" variant="secondary" size="sm" className="h-10" disabled={pending} onClick={() => {
              setTurns([]);
              setDraft("");
            }}>
              <Plus size={15} aria-hidden /> 新对话
            </Button>
          )}
        </div>

        <div role="log" aria-label="问答记录" className="min-h-40 space-y-5 px-4 py-5 sm:min-h-48 sm:px-6">
          {turns.length === 0 && (
            <div className="flex items-start gap-3">
              <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-brand-100 text-brand-800" aria-hidden="true">
                <MessageCircle size={16} />
              </span>
              <div className="min-w-0">
                <p className="mb-3 text-sm leading-relaxed">
                  {selectedRecipe ? `关于《${selectedRecipe.name}》，想问点什么？` : "今天想做什么？也可以挑一道菜来问。"}
                </p>
                <div className="flex flex-wrap gap-2">
                  {quickPrompts.map((prompt) => (
                    <Button key={prompt} type="button" variant="secondary" size="sm" disabled={loadingRecipe}
                      className="h-auto min-h-9 whitespace-normal bg-paper py-1 text-left" onClick={() => { void send(prompt); }}>
                      {prompt}
                    </Button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {turns.map((turn, index) => {
            const last = index === turns.length - 1;
            return (
              <div className="space-y-3" key={index}>
                <div className="ml-auto w-fit max-w-[90%] rounded-[20px] rounded-tr-sm bg-brand-100 px-4 py-3 text-ink sm:max-w-[80%]">
                  <p className="sr-only">你问</p>
                  {turn.recipe && <p className="mb-1 text-xs font-medium text-brand-700">{turn.recipe.name}</p>}
                  <p className="whitespace-pre-wrap text-[14px] leading-relaxed [overflow-wrap:anywhere]">{turn.question}</p>
                </div>
                {turn.reply && <Answer reply={turn.reply} />}
                {turn.error && (
                  <div className="flex flex-wrap items-center gap-2 rounded-2xl border border-line bg-paper px-3 py-2 text-sm text-danger">
                    <p role="alert" className="min-w-0 flex-1 [overflow-wrap:anywhere]">{turn.error}</p>
                    {last && (
                      <Button type="button" variant="secondary" size="sm" disabled={pending}
                        onClick={() => { void send(turn.question, turn); }}>
                        <RotateCcw size={14} aria-hidden /> 重试
                      </Button>
                    )}
                  </div>
                )}
                {last && pending && (
                  <p className="flex w-fit items-center gap-2 rounded-2xl border border-line bg-paper px-4 py-3 text-sm text-muted" role="status">
                    <LoaderCircle size={16} aria-hidden className="motion-safe:animate-spin" /> 正在准备回答…
                  </p>
                )}
              </div>
            );
          })}
          <div ref={conversationEnd} aria-hidden="true" />
        </div>

        <form className="border-t border-line bg-paper/70 px-4 py-4 sm:px-6" onSubmit={onSubmit}>
          <label htmlFor="assistant-question" className="sr-only">输入问题</label>
          <div className="flex flex-col gap-2.5 sm:flex-row sm:items-end">
            <Textarea id="assistant-question" rows={2} className="min-w-0 resize-y text-base sm:text-sm" maxLength={QUESTION_LIMIT}
              placeholder={selectedRecipe ? `问问「${selectedRecipe.name}」` : "例如：番茄炒蛋配什么菜？"}
              value={draft} onChange={(event) => setDraft(event.target.value)} />
            <Button type="submit" className="h-11 self-end sm:shrink-0" disabled={pending || loadingRecipe || !draft.trim()}>
              <Send size={16} aria-hidden /> 发送
            </Button>
          </div>
        </form>
      </Card>
    </section>
  );
}
