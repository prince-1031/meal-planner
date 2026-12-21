export type Zone = "蔬菜" | "肉蛋" | "水产" | "主食" | "调料" | "其他";
export type Category = "家常" | "荤菜" | "素菜" | "汤" | "主食";
export type Slot = "lunch" | "dinner";

export interface RecipeItem {
  ingredientId: string;
  amount: string | null;
  unit: string | null;
  hint: string | null;
  text: string;
}

export interface Recipe {
  id: string;
  name: string;
  category: Category;
  minutes: number;
  tags: string[];
  steps: string;
  imageUrl?: string | null;
  items: RecipeItem[];
}

export interface Ingredient {
  id: string;
  name: string;
  zone: Zone;
  defaultUnit: string;
  price: string | null;
}

export interface Member {
  id: string;
  name: string;
  avoidIds: string[];
}

export interface Meal {
  date: string;
  slot: Slot;
  recipeId: string | null;
  sideIds: string[];
  locked: boolean;
}

export interface Menu {
  id: string;
  startDate: string;
  state: "draft" | "confirmed" | "listed";
  meals: Meal[];
}

export interface ShoppingItem {
  ingredientId: string;
  name: string;
  zone: string;
  amount: string;
  unit: string;
  sources: string[];
}

export interface ShoppingList {
  id: string;
  menuId: string;
  state: "valid" | "stale";
  items: ShoppingItem[];
}

export interface Plan {
  id: string;
  name: string;
  savedAt: string;
}

export interface Settings {
  workdayMinuteLimit: number;
  people?: number;
  restrictedSlots: string[];
  softWeights: Record<string, number>;
  generator: { attempts: number; candidates: number };
}

export interface Bootstrap {
  recipes: Recipe[];
  ingredients: Ingredient[];
  members: Member[];
  menu: Menu | null;
  settings: Settings;
  plans: Plan[];
}

export interface CandidateMeal {
  date: string;
  slot: Slot;
  recipeId: string;
  sideIds: string[];
}

export interface Candidate {
  cost: {
    subtotal: string;
    budget: string | null;
    status: "within" | "over" | "unknown" | "unset";
    gaps: { name: string; reason: "missing_price" | "unknown_amount" | "unit_mismatch" | "missing_recipe" }[];
  };
  factors: { key: string; label: string; weight: number; score: number | null }[];
  score: number;
  violations: string[];
  meals: CandidateMeal[];
}

export interface GenerateResult {
  seed: number;
  candidates: Candidate[];
}
