import { BowlArt, BroccoliArt, EggArt, FishArt, RiceArt } from "@/components/FoodArt";

export function CategoryArt({
  category,
  className,
}: {
  category: string;
  className?: string;
}) {
  const Art =
    category === "家常"
      ? EggArt
      : category === "荤菜"
        ? FishArt
        : category === "素菜"
          ? BroccoliArt
          : category === "汤"
            ? BowlArt
            : RiceArt;
  return <Art className={className} />;
}
