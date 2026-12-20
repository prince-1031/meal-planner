import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

const ink = "#415C4B";
const paper = "#FFF8E6";
type ChefPose = "welcome" | "cooking" | "planning";

/** 原创「食单小厨」：大耳朵、条纹尾巴、胡萝卜口袋。 */
export function ChefCat({ className, pose = "welcome" }: {
  className?: string;
  pose?: ChefPose;
}) {
  return (
    <svg viewBox="0 0 160 160" className={className} fill="none" aria-hidden="true" focusable="false">
      <g stroke={ink} strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round">
        {/* 尾巴与围裙先画，前爪再随动作叠放。 */}
        <path d="M107 127c23 5 37-6 31-18-4-9-15-4-12 2 2 4 7 2 7 0" fill={paper} />
        <path d="m127 124 4 6m-13-4 2 6" strokeWidth="2" />
        <path d="M57 81c-9 13-13 32-10 56 17 8 48 7 65-1 0-23-5-43-17-54" fill={paper} />
        <path d="m61 87-8 45c15 5 30 6 48 0l-9-45" fill="#E6E9D4" />
        <path d="M67 85c0 11 18 12 20 0m-29 52-2 10 15 1 2-8m15 0 1 8 15-1-3-11" fill={paper} />
        <path d="m67 112 19 1-1 13-16-1Z" fill={paper} strokeWidth="2" />
        <path d="m77 116-3 7 7-5m-4-2-2-3m3 3 3-3" stroke="#B88048" strokeWidth="1.7" />
        {/* 不对称耳尖与略扁的面颊，避免几何圆头像。 */}
        <path d="m48 49-6-22 21 13c10-3 21-3 31 0l19-14-2 27c8 24-4 37-33 37-30 0-43-15-30-41Z" fill={paper} />
        <path d="m48 34 3 12 9-4m44-7-10 9 11 3" stroke="#C79A77" strokeWidth="2" />
        <path d="M59 64c0-5 5-6 6-1m25 0c2-5 7-4 8 0" strokeWidth="2.5" />
        <path d="m74 69 7-1-3 5Z" fill={ink} strokeWidth="1.5" />
        <path d="M78 73c0 7-7 7-8 3m8-3c0 7 6 8 9 3" strokeWidth="2" />
        <path d="m43 66 10 2m-12 5 11-1m52-3 11-3m-10 7 13 1" strokeWidth="1.8" />
        <path d="m56 75 2 2m3-3 2 2m30 0 2-2m3 3 2-2" stroke="#C79A77" strokeWidth="2" />
        {/* 蓬松厨师帽，保留手画的折线。 */}
        <path d="M58 30c-18-6-15-23-3-21 4 0 6 4 7 7 0-15 18-16 22-3 5-12 22-6 21 4-1 8-7 11-12 12l-1 15-34-1Z" fill="#FFFCF1" />
        <path d="m59 35 32 1m-26-6 1-7m14 7 1-8m7 8 3-7" strokeWidth="1.8" />
        {pose === "welcome" && <>
          <path d="M54 96c-12-1-13-11-14-18-1-8-8-10-11-5-4 8 1 28 19 35" fill={paper} />
          <path d="m29 80 4-1m-3-5 4 1m65 20c13 1 18 14 9 19-5 3-10-4-9-9" fill={paper} strokeWidth="2.4" />
          <path d="m21 57-4-6m7 5-1-7m-7 15-7-2" strokeWidth="2" />
        </>}
        {pose === "cooking" && <>
          <path d="m114 69-18 44m16-48c7-9 15-5 11 3-2 5-7 6-11 4" fill="#E7D4AE" />
          <path d="M46 99c-13-3-18 5-12 12 5 6 14 3 20-1m42-11c4-8 14-5 15 1 0 5-6 9-12 6" fill={paper} />
          <path d="M34 116c15-4 46-5 64-1l-5 21c-11 9-37 9-51 0Z" fill="#E6E9D4" />
          <path d="M34 116c12 5 49 5 64-1m-64 5-10-1 1 8 11 1m62-8 9-1 1 8-12 1" />
          <path d="M52 105c-4-7 4-8 1-13m15 11c-4-7 4-8 1-14" strokeWidth="1.8" />
        </>}
        {pose === "planning" && <>
          <path d="m42 101 31-5 5 39-32 6Zm31-5 32 7 2 37-29-5" fill="#FFFCF1" />
          <path d="m53 112 12-2m-11 8 11-2m20-5 13 3m-12 4 12 3m-14 5 14 2" strokeWidth="1.8" />
          <path d="M42 106c-10-4-15 3-11 9 2 3 9 4 14 0m62-6c9-2 14 6 8 11-3 3-7 1-10-3" fill={paper} />
        </>}
        <path d="m121 45 2-5 2 5 5 2-5 2-2 5-2-5-5-2Z" fill="#E6E9D4" strokeWidth="1.5" />
      </g>
    </svg>
  );
}

export function SpeechBubble({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "relative inline-block rounded-[16px] border border-line bg-paper px-3.5 py-2 font-serif text-[13px] text-ink shadow-[2px_2px_0_rgba(43,42,35,.05)]",
        className,
      )}
    >
      {children}
      <span className="absolute -bottom-1.5 left-5 h-3 w-3 rotate-45 border-b border-r border-line bg-paper" />
    </div>
  );
}
