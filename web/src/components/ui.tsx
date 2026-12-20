import { X } from "lucide-react";
import type {
  ButtonHTMLAttributes,
  HTMLAttributes,
  InputHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
  TextareaHTMLAttributes,
} from "react";
import { useEffect } from "react";
import { cn } from "@/lib/utils";

type Variant = "primary" | "secondary" | "ghost" | "danger";

const variantClass: Record<Variant, string> = {
  primary:
    "border border-brand bg-brand text-paper hover:border-brand-dark hover:bg-brand-dark disabled:border-brand-200 disabled:bg-brand-200",
  secondary:
    "border border-line bg-transparent text-ink hover:border-brand-300 hover:bg-brand-50/60 disabled:text-muted/60",
  ghost: "border border-transparent text-muted hover:bg-brand-50 hover:text-brand-800",
  danger:
    "border border-danger bg-danger text-paper hover:border-[#9c3b26] hover:bg-[#9c3b26]",
};

export function Button({
  variant = "primary",
  size = "md",
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
  size?: "sm" | "md";
}) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-1.5 rounded-full font-medium tracking-wide transition-colors duration-150 disabled:cursor-not-allowed",
        size === "sm" ? "h-8 px-3.5 text-xs" : "h-10 px-5 text-[13px]",
        variantClass[variant],
        className,
      )}
      {...props}
    />
  );
}

export function Card({
  className,
  children,
  ...props
}: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "paper-surface rounded-card border border-line",
        className,
      )}
      {...props}
    >
      {children}
    </div>
  );
}

const badgeTone = {
  neutral: "border-line text-muted",
  brand: "border-brand-300 text-brand-700",
  warn: "border-[#D9C39A] text-[#8A6428]",
  danger: "border-[#DDB3A8] text-danger",
  blue: "border-brand-200 text-brand-700",
};
export type BadgeTone = keyof typeof badgeTone;

export function Badge({
  tone = "neutral",
  children,
}: {
  tone?: BadgeTone;
  children: ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] tracking-wide",
        badgeTone[tone],
      )}
    >
      {children}
    </span>
  );
}

export function Chip({
  active = false,
  onClick,
  children,
  className,
}: {
  active?: boolean;
  onClick?: () => void;
  children: ReactNode;
  className?: string;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        "inline-flex h-9 shrink-0 items-center gap-1.5 rounded-full border px-3.5 text-[13px] transition-colors",
        active
          ? "border-brand bg-brand text-paper"
          : "border-line bg-transparent text-muted hover:border-brand-300 hover:text-ink",
        className,
      )}
    >
      {children}
    </button>
  );
}

const fieldBase =
  "w-full rounded-[14px] border border-line bg-paper px-3.5 text-sm text-ink outline-none transition placeholder:text-muted/60 focus:border-brand-400 focus:ring-2 focus:ring-brand-200/60 disabled:bg-bg disabled:text-muted";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn(fieldBase, "h-11", className)} {...props} />;
}

export function Textarea({
  className,
  ...props
}: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={cn(fieldBase, "py-2.5", className)} {...props} />;
}

export function Select({
  className,
  children,
  ...props
}: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={cn(fieldBase, "h-11 cursor-pointer pr-8", className)} {...props}>
      {children}
    </select>
  );
}

export function Field({
  label,
  hint,
  children,
  className,
}: {
  label: string;
  hint?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <label className={cn("block space-y-1.5", className)}>
      <span className="text-[11px] tracking-[0.08em] text-muted">{label}</span>
      {children}
      {hint && <span className="block text-[11px] leading-relaxed text-muted">{hint}</span>}
    </label>
  );
}

export function Tape({
  className,
  rotate = "-rotate-3",
}: {
  className?: string;
  rotate?: string;
}) {
  return (
    <span
      aria-hidden
      className={cn(
        "pointer-events-none absolute h-6 w-20 bg-[#CDB783]/90 shadow-[0_1px_3px_rgba(43,42,35,.18)]",
        rotate,
        className,
      )}
      style={{
        clipPath: "polygon(2% 10%, 98% 0, 100% 90%, 0 100%)",
        backgroundImage:
          "repeating-linear-gradient(90deg, rgba(255,255,255,.22) 0 2px, transparent 2px 6px)",
      }}
    />
  );
}

export function StickyNote({
  children,
  className,
  rotate = "-rotate-2",
}: {
  children: ReactNode;
  className?: string;
  rotate?: string;
}) {
  return (
    <div
      className={cn(
        "relative inline-block rounded-[3px] bg-[#F1E3B4] px-3 py-1.5 font-serif text-[12px] text-[#5B4A28] shadow-[2px_3px_0_rgba(43,42,35,.07)]",
        rotate,
        className,
      )}
    >
      <span className="absolute -top-1 left-1/2 h-2.5 w-2.5 -translate-x-1/2 rounded-full bg-[#C7B283] shadow-[0_1px_1px_rgba(43,42,35,.25)]" />
      {children}
    </div>
  );
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow?: string;
  title: ReactNode;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="mb-5 flex flex-col gap-4 sm:mb-6 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        {eyebrow && (
          <p className="mb-1 text-[11px] tracking-[0.22em] text-muted">{eyebrow}</p>
        )}
        <div className="flex items-start gap-2">
          <h1 className="font-serif text-[26px] font-bold leading-tight tracking-tight text-ink sm:text-[30px]">
            {title}
          </h1>
          <svg
            className="mt-2 h-4 w-4 shrink-0 text-brand-400"
            viewBox="0 0 24 24"
            fill="none"
            aria-hidden
          >
            <path
              d="M12 2c1.2 5.6 4.2 8.6 10 10-5.8 1.4-8.8 4.4-10 10-1.2-5.6-4.2-8.6-10-10 5.8-1.4 8.8-4.4 10-10Z"
              stroke="currentColor"
              strokeWidth="1.4"
              strokeLinejoin="round"
            />
          </svg>
        </div>
        <svg
          className="mt-1 h-2.5 w-28 text-brand-500/50"
          viewBox="0 0 120 10"
          fill="none"
          preserveAspectRatio="none"
          aria-hidden
        >
          <path
            d="M2 6c18-4 34 3 52 0s32-4 64 1"
            stroke="currentColor"
            strokeWidth="2.4"
            strokeLinecap="round"
          />
        </svg>
        {description && (
          <p className="mt-1.5 text-[12px] leading-relaxed text-muted sm:text-[13px]">
            {description}
          </p>
        )}
      </div>
      {actions && (
        <div className="flex w-full flex-wrap items-center gap-2 sm:w-auto sm:shrink-0">
          {actions}
        </div>
      )}
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-card border border-dashed border-line bg-card/60 px-6 py-14 text-center">
      {icon && <div className="mb-3">{icon}</div>}
      <p className="font-serif text-[17px] font-bold tracking-tight">{title}</p>
      {description && (
        <p className="mt-1.5 max-w-md text-[13px] leading-relaxed text-muted">
          {description}
        </p>
      )}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function Spinner({ label = "加载中…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 py-20 text-sm text-muted">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-brand-200 border-t-brand-600" />
      {label}
    </div>
  );
}

export function Dialog({
  open,
  onClose,
  title,
  children,
  footer,
  width = "max-w-lg",
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  footer?: ReactNode;
  width?: string;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-[#2b2a23]/40 p-0 backdrop-blur-[3px] sm:items-center sm:p-4"
      onMouseDown={onClose}
    >
      <div
        className={cn(
          "paper-surface w-full overflow-hidden rounded-t-[28px] border border-line sm:rounded-[28px]",
          width,
        )}
        onMouseDown={(event) => event.stopPropagation()}
        role="dialog"
        aria-modal="true"
      >
        <div className="mx-auto mt-3 h-1.5 w-10 rounded-full bg-line sm:hidden" />
        <div className="flex items-center justify-between border-b border-line px-5 py-4 sm:px-6">
          <h2 className="font-serif text-[19px] font-bold tracking-tight">{title}</h2>
          <button
            className="rounded-full p-1.5 text-muted transition hover:bg-brand-50 hover:text-brand-800"
            onClick={onClose}
            aria-label="关闭"
          >
            <X size={18} />
          </button>
        </div>
        <div className="max-h-[78vh] overflow-y-auto px-5 py-5 sm:max-h-[70vh] sm:px-6">
          {children}
        </div>
        {footer && (
          <div className="grid grid-cols-2 gap-2 border-t border-line bg-bg/60 px-5 py-3.5 sm:flex sm:justify-end sm:px-6">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}

export function Segmented<T extends string>({
  options,
  value,
  onChange,
  className,
}: {
  options: { value: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
  className?: string;
}) {
  return (
    <div className={cn("flex rounded-full border border-line bg-paper p-1", className)}>
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          onClick={() => onChange(option.value)}
          className={cn(
            "flex-1 rounded-full py-1.5 text-[12px] transition-colors",
            option.value === value
              ? "bg-brand text-paper"
              : "text-muted hover:text-ink",
          )}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

export function Stat({
  label,
  value,
  hint,
  icon,
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  icon?: ReactNode;
}) {
  return (
    <Card className="p-4">
      <div className="flex items-start justify-between gap-3">
        <p className="text-[10px] tracking-[0.12em] text-muted">{label}</p>
        {icon && <span className="text-brand-600">{icon}</span>}
      </div>
      <p className="mt-2.5 font-serif text-[24px] font-bold leading-none tracking-tight tabular-nums">
        {value}
      </p>
      {hint && <p className="mt-1.5 text-[11px] leading-relaxed text-muted">{hint}</p>}
    </Card>
  );
}
