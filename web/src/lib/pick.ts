import type { Recipe, Settings, Slot } from "@/api/types";

/** 与服务端一致的可选范围：排除忌口、已用过、工作日超时的菜。 */
export function eligibleRecipes({
  recipes,
  usedIds,
  avoidIds,
  date,
  slot,
  settings,
  excludeId,
}: {
  recipes: Recipe[];
  usedIds: Set<string>;
  avoidIds: Set<string>;
  date: string;
  slot: Slot;
  settings?: Settings;
  excludeId?: string;
}): Recipe[] {
  const weekday = (() => {
    const day = new Date(`${date}T00:00:00`).getDay();
    return day >= 1 && day <= 5;
  })();

  const limit =
    weekday && slot === "dinner" && settings
      ? settings.workdayMinuteLimit
      : Infinity;

  return recipes
    .filter((recipe) => recipe.id !== excludeId)
    .filter((recipe) => !usedIds.has(recipe.id))
    .filter((recipe) => recipe.minutes <= limit)
    .filter(
      (recipe) => !recipe.items.some((item) => avoidIds.has(item.ingredientId)),
    )
    .sort((left, right) => left.minutes - right.minutes);
}
