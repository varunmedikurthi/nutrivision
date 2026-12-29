import { Component, computed, effect, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Api } from '../../services/api.service';
import { CapitalPipe, GramsPipe, MACROS, MEALS, NiceDatePipe, WholePipe, grams } from '../../shared/format';
import { Modal } from '../../shared/modal.directive';
import { Ui } from '../../services/ui.service';
import { Food, History, Meal, MealItem } from '../../shared/types';

@Component({
  selector: 'app-history',
  imports: [RouterLink, CapitalPipe, GramsPipe, NiceDatePipe, WholePipe, Modal],
  templateUrl: './history.component.html',
  styleUrl: './history.component.css',
})
export class HistoryComponent {
  private readonly api = inject(Api);
  private readonly ui = inject(Ui);
  protected readonly mealTypes = MEALS;
  protected readonly filters = signal({ from: '', to: '', type: '' });
  protected readonly filtered = computed(() => Object.values(this.filters()).some(Boolean));
  protected readonly page = signal(1);
  protected readonly data = signal<History | null>(null);
  protected readonly editing = signal<MealItem | null>(null);
  protected readonly newFood = signal<Food | null>(null);
  protected readonly problem = signal('');
  private readonly again = signal(0);
  protected readonly byDay = computed(() => {
    const out: { date: string; meals: Meal[] }[] = [];
    for (const m of this.data()?.meals ?? []) out.at(-1)?.date === m.date ? out.at(-1)!.meals.push(m) : out.push({ date: m.date, meals: [m] });
    return out;
  });
  constructor() {
    let latest = 0;
    effect(() => {
      this.again();
      const call = ++latest, page = this.page(), f = Object.fromEntries(Object.entries(this.filters()).filter(([, v]) => v));
      this.api.history({ ...f, page, size: 10 }).then(d => {
        if (call !== latest) return;
        if (page > 1 && !d.meals.length) this.page.set(page - 1); else this.data.set(d);
      }, e => this.ui.fail(e));
    });
  }
  protected filter(change: Partial<{ from: string; to: string; type: string }>) { this.page.set(1); this.filters.update(f => ({ ...f, ...change })); }
  protected macros(m: Meal) { return MACROS.map(x => `${x.name} ${grams(m.totals[x.key])}`).join(', '); }
  protected why(i: MealItem) {
    return [i.corrected_from ? `You corrected this from ${i.corrected_from}.` : i.confidence !== null ? `Model ${Math.round(i.confidence * 100)}% sure.` : 'Added by hand.',
      { assumed: 'Assumed serving.', reference: 'Weight from a reference object.', manual: 'Weight you entered.' }[i.weight_source]].join(' ');
  }
  protected edit(i: MealItem) { this.newFood.set(null); this.problem.set(''); this.editing.set(i); }
  protected async changeFood() { const f = await this.ui.pickFood('Change food'); if (f) this.newFood.set(f); }
  protected async save(e: Event, i: MealItem, weight: number) {
    e.preventDefault();
    try {
      const { meal } = await this.api.changeItem(i.meal_item_id, { food_id: this.newFood()?.food_id ?? i.food.food_id, ...(weight === i.weight ? {} : { weight: weight || 0 }) });
      this.data.update(d => d && { ...d, meals: d.meals.map(m => m.meal_id === meal.meal_id ? meal : m) });
      this.editing.set(null); this.ui.toast('Changes saved');
    } catch (x) { this.problem.set((x as Error).message); }
  }
  protected async remove(m: Meal) {
    if (!await this.ui.ask({ title: 'Delete this meal?', text: 'Its foods and photo will be removed. This cannot be undone.', action: 'Delete meal' })) return;
    try { await this.api.deleteMeal(m.meal_id); this.ui.toast('Meal deleted'); this.again.update(n => n + 1); } catch (x) { this.ui.fail(x); }
  }
}
