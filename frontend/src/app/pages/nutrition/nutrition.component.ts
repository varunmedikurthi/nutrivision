import { Component, computed, effect, inject, signal } from '@angular/core';
import { Api } from '../../services/api.service';
import { MACROS, MEALS, NiceDatePipe, WholePipe, capital, isoDate } from '../../shared/format';
import { BarChartComponent, calorieBar, calorieSeries, dayLabels, macroSeries } from '../../components/bar-chart/bar-chart.component';
import { Ui } from '../../services/ui.service';
import { Nutrient, Summary } from '../../shared/types';

@Component({
  selector: 'app-nutrition',
  imports: [NiceDatePipe, WholePipe, BarChartComponent],
  templateUrl: './nutrition.component.html',
  styleUrl: './nutrition.component.css',
})
export class NutritionComponent {
  protected readonly today = isoDate();
  protected readonly day = signal(this.today);
  protected readonly days = signal(7);
  protected readonly data = signal<Summary | null>(null);
  protected readonly mealNames = MEALS.map(capital);
  protected readonly rows: { key: Nutrient; long: string; color: string; unit: string }[] = [{ key: 'calories', long: 'Calories', color: '#4a2263', unit: 'kcal' }, ...MACROS.map(m => ({ ...m, unit: 'g' }))];
  private readonly on = <T,>(f: (s: Summary) => T[]) => computed(() => { const s = this.data(); return s ? f(s) : []; });
  protected readonly names = this.on(dayLabels);
  protected readonly calories = this.on(calorieSeries);
  protected readonly macros = this.on(macroSeries);
  protected readonly byMeal = this.on(s => [calorieBar(MEALS.map(m => s.by_meal_type[m].calories))]);
  constructor() {
    const api = inject(Api), ui = inject(Ui);
    let latest = 0;
    effect(() => {
      const call = ++latest;
      api.summary(this.day(), this.days()).then(s => { if (call === latest) this.data.set(s); }, e => ui.fail(e));
    });
  }
}
