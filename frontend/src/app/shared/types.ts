export type Nutrient = 'calories' | 'protein' | 'carbohydrates' | 'fat' | 'fibre';
export type Nutrients = Record<Nutrient, number>;
export type MealType = 'breakfast' | 'lunch' | 'snack' | 'dinner';
export type WeightSource = 'assumed' | 'reference' | 'manual';
export type Box = [number, number, number, number];
export type GoalKey = 'calorie_goal' | 'protein_goal' | 'carbohydrate_goal' | 'fat_goal' | 'fibre_goal';

export type User = { name: string; email: string } & Record<GoalKey, number>;

export interface Food {
  food_id: number; key: string; name: string; group: string; diet: string;
  per_100g: Nutrients; serving: { label: string; grams: number }; source: string; source_ref: string;
}
export interface Finding {
  food: Food; confidence: number; state: 'confident' | 'uncertain' | 'unknown' | 'not_food'; count: number;
  alternatives: { food: Food; confidence: number }[]; boxes: Box[]; weight: number; weight_source: WeightSource; proof: string;
}
export interface Analysis { analysis: string; state: 'ok' | 'unknown' | 'not_food'; items: Finding[]; unnamed: Finding[]; heatmap: string; }
export interface MealItem {
  meal_item_id: number; food: Food; weight: number; weight_source: WeightSource; confidence: number | null;
  corrected_from: string | null; nutrients: Nutrients;
}
export interface Meal { meal_id: number; date: string; type: MealType; items: MealItem[]; image: string | null; totals: Nutrients; }
export interface History { meals: Meal[]; page: number; pages: number; total: number; }
export interface Summary {
  date: string; day: Nutrients; by_meal_type: Record<MealType, Nutrients>; days: ({ date: string } & Nutrients)[];
  days_logged: number; average: Nutrients; goals: Nutrients; top_foods: { name: string; times: number; calories: number }[];
}
export interface About {
  count: number; plate: { key: string; name: string; grams: number; calories: number }[]; groups: { name: string; foods: string[] }[];
  report: null | {
    test_images: number; accuracy: number; top5_accuracy: number; precision_macro: number; recall_macro: number; f1_macro: number;
    groups: Record<'food101' | 'indian' | 'not_food', { accuracy: number }>;
  };
}
