import type { ReactNode } from "react";
import { ChefCat } from "@/components/Doodle";
import { cn } from "@/lib/utils";

/** 原创食物小涂鸦：不规则纸片轮廓、森林绿墨线和各不相同的小表情。 */
type ArtProps = { className?: string };

const ink = "#415C4B";
const cream = "#FFF8E6";
const leaf = "#DAE2C8";
const blush = "#DCA88E";

function FoodDoodle({ className, children }: ArtProps & { children: ReactNode }) {
  return (
    <svg viewBox="0 0 64 64" className={className} fill="none" stroke={ink}
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true" focusable="false">
      {children}
    </svg>
  );
}

export function TomatoArt({ className }: ArtProps) {
  return (
    <FoodDoodle className={className}>
      <path d="M31 22c-7-5-18-2-21 7-3 8-1 18 5 23 4 4 10 5 17 3 8 3 17 0 21-7 4-6 4-17-1-23-4-5-14-7-21-3Z" fill={cream} />
      <path d="M12 39c2 9 7 13 15 13 8-2 11 1 17-2 5-2 7-7 8-10-1 9-8 14-17 13-5-1-8 1-13-1-6-2-9-6-10-13Z" fill="#E9C3AC" stroke="none" />
      <path d="M32 23c-5 1-10-1-14-4l9-1-3-7 8 5 7-6-1 8 9 1c-4 4-8 5-13 4l-3 6-2-6Z" fill={leaf} strokeWidth="1.8" />
      <path d="M32 16c-1-4 1-7 4-8" />
      <path d="m17 31-2 5m3-2-1 4" strokeWidth="1.3" />
      <path d="m25 35 .2 3m13-2-.1 3" strokeWidth="2.5" />
      <path d="M28 43c2 4 6 4 9-1" strokeWidth="1.8" />
      <path d="m20 41 2 1m20-1 2-1" stroke={blush} strokeWidth="2.6" />
    </FoodDoodle>
  );
}

export function EggArt({ className }: ArtProps) {
  return (
    <FoodDoodle className={className}>
      <path d="M12 25c1-8 10-9 15-5 5-8 16-8 20-1 8-1 12 6 9 12 5 6 1 15-5 16-2 8-12 10-18 5-6 5-16 1-17-5-10-1-12-11-7-16-1-2 0-4 3-6Z" fill={cream} />
      <path d="M22 33c0-6 5-11 11-11 7-1 13 5 12 12 0 7-6 12-13 11-6 0-11-5-10-12Z" fill="#E6C57D" strokeWidth="1.8" />
      <path d="M27 27c1-1 3-2 5-2" stroke={cream} strokeWidth="2.6" />
      <path d="m27 33 .2 2m11-2-.1 2" strokeWidth="2.4" />
      <path d="M30 38c2 2 4 2 6-1" strokeWidth="1.6" />
      <path d="m16 40-2 3m4-1-1 2m30 1 3-1" strokeWidth="1.2" />
    </FoodDoodle>
  );
}

export function BroccoliArt({ className }: ArtProps) {
  return (
    <FoodDoodle className={className}>
      <path d="M27 36c2 7 1 14-2 20 5 2 11 2 16-1-4-6-6-12-5-19Z" fill={cream} />
      <path d="m31 43 1 9m1-14 6 4" strokeWidth="1.4" />
      <path d="M18 16c-1-8 10-12 15-6 5-7 17-2 16 6 9 2 12 11 6 17 2 8-8 14-14 10-5 6-13 5-17 0-8 4-17-3-13-11-7-5-3-15 7-16Z" fill={leaf} />
      <path d="M18 19c1-4 5-5 8-3m11-2c3-2 7 0 7 3M13 29c-1-3 1-5 3-5" strokeWidth="1.3" />
      <path d="m26 28 .1 3m13-3-.2 3" strokeWidth="2.5" />
      <path d="M30 36c0-3 5-3 5 0 0 4-5 4-5 0Z" fill={cream} strokeWidth="1.6" />
      <path d="m21 35 2 .5m19-1 2-.4" stroke={blush} strokeWidth="2.4" />
    </FoodDoodle>
  );
}

export function BowlArt({ className }: ArtProps) {
  return (
    <FoodDoodle className={className}>
      <path d="M22 21c-5-6 4-8 0-14m11 15c5-5-4-8 0-13m10 13c-4-5 3-7 1-11" strokeWidth="1.7" />
      <path d="M10 32c1 12 6 21 20 22 14 1 22-8 24-21l-44-1Z" fill={cream} />
      <path d="M10 32c2-5 14-7 23-6 11 0 21 3 21 7-1 4-14 6-24 5-11 0-20-2-20-6Z" fill="#E7D9AC" strokeWidth="1.8" />
      <path d="m19 30 3 1m6-2 2 1m10 0 3 1" strokeWidth="1.3" />
      <path d="M23 44c1-2 3-2 5 0m9-2v2" strokeWidth="1.9" />
      <path d="M29 48c2 2 5 2 7-1" strokeWidth="1.6" />
      <path d="m18 43-2-1m29 3 2-1" stroke={blush} strokeWidth="2.4" />
      <path d="M24 57c5 1 12 1 17-1" strokeWidth="1.3" />
    </FoodDoodle>
  );
}

export function FishArt({ className }: ArtProps) {
  return (
    <FoodDoodle className={className}>
      <path d="M25 22c3-7 9-10 13-9l-1 9m-10 22 6 9c4-1 7-4 8-8" fill={leaf} />
      <path d="M45 30c4-5 8-7 12-9-1 5-1 7-3 11 3 3 3 8 3 12-5-2-8-4-12-8Z" fill={leaf} />
      <path d="M7 34c4-9 13-15 24-14 8 0 13 5 17 13-4 9-11 15-20 14-10 0-17-5-21-13Z" fill={cream} />
      <path d="M28 22c5 5 6 16 1 23" strokeWidth="1.6" />
      <path d="M32 37c4-1 6 0 8 3-4 2-6 2-8 1" fill={leaf} strokeWidth="1.5" />
      <path d="m17 29 .2 3m7-2-.1 3" strokeWidth="2.4" />
      <path d="M17 37c2 3 5 3 7 0" strokeWidth="1.7" />
      <path d="m14 35-2 .5" stroke={blush} strokeWidth="2.5" />
      <path d="m37 25 2 2m-2 3 2 2m13-4 2-1m-2 10 2 2" strokeWidth="1.2" />
    </FoodDoodle>
  );
}

export function CarrotArt({ className }: ArtProps) {
  return (
    <FoodDoodle className={className}>
      <path d="M29 26c-9-2-12-9-10-15 6 2 10 7 11 12-1-7 1-13 6-16 4 7 1 14-3 19 5-8 11-9 16-6-3 6-9 9-16 9Z" fill={leaf} strokeWidth="1.8" />
      <path d="M23 28c-5 7-3 15 2 23 3 4 6 6 8 7 4-3 6-8 9-15 2-5 3-12-1-16-4-4-13-3-18 1Z" fill={cream} />
      <path d="M37 29c5 9 0 19-4 25 6-6 9-14 8-20 0-2-2-4-4-5Z" fill="#E7BE91" stroke="none" />
      <path d="m24 43 5-1m7 6 3-1m-11 4 3-1" strokeWidth="1.3" />
      <path d="M25 34c1-2 3-2 4 0m6 0c1-2 3-2 4 0" strokeWidth="1.9" />
      <path d="M29 39c2 2 4 2 6-1" strokeWidth="1.6" />
      <path d="m24 38 2 1m13-1 1-1" stroke={blush} strokeWidth="2.2" />
    </FoodDoodle>
  );
}

export function RiceArt({ className }: ArtProps) {
  return (
    <FoodDoodle className={className}>
      <path d="m43 28 8-20m-3 22 8-19" strokeWidth="2" />
      <path d="M13 31c-1-4 2-7 6-7 1-4 5-6 9-4 3-5 8-4 11 0 5-2 10 1 10 6 4 0 6 4 4 8Z" fill={cream} />
      <path d="m20 28 2-2m6 2 2 1m6-5 2 1m4 4 2-1" strokeWidth="1.3" />
      <path d="M10 33c1 12 7 21 21 22 13 0 21-8 23-21-12 3-31 3-44-1Z" fill={cream} />
      <path d="M15 40c3 6 7 10 13 10" stroke="#C6D0B6" strokeWidth="2.8" />
      <path d="m25 41 .2 2m13-2-.1 2" strokeWidth="2.4" />
      <path d="M29 47c2 3 5 3 7 0" strokeWidth="1.7" />
      <path d="m20 45 2 1m20-1 2-1" stroke={blush} strokeWidth="2.3" />
      <path d="M26 58c5 1 11 .5 15-1" strokeWidth="1.3" />
    </FoodDoodle>
  );
}

/** 周菜单页眉里的厨师猫和食物涂鸦。 */
export function HeroFoodArt({ className }: ArtProps) {
  return (
    <div className={cn("pointer-events-none relative h-[88px] w-[100px] md:h-20 md:w-36", className)} aria-hidden="true">
      <ChefCat pose="planning" className="absolute left-2 top-0 h-[84px] w-[84px] -rotate-3 md:left-6" />
      <TomatoArt className="absolute bottom-1 left-0 h-8 w-8 -rotate-12 md:h-10 md:w-10" />
      <BowlArt className="absolute bottom-2 right-0 h-9 w-9 rotate-6 md:h-11 md:w-11" />
    </div>
  );
}
