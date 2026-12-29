import { Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Api } from '../../services/api.service';
import { WholePipe, capital, isoDate, niceDate, whole } from '../../shared/format';
import { BarChartComponent, calorieSeries, dayLabels } from '../../components/bar-chart/bar-chart.component';
import { ThaliComponent } from '../../components/thali/thali.component';
import { Ui } from '../../services/ui.service';
import { Meal, Summary } from '../../shared/types';

@Component({
  selector: 'app-dashboard',
  imports: [RouterLink, WholePipe, ThaliComponent, BarChartComponent],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.css',
})
export class DashboardComponent {
  protected readonly summary = signal<Summary | null>(null);
  protected readonly meals = signal<Meal[]>([]);
  protected readonly labels = dayLabels;
  protected readonly bars = calorieSeries;
  protected readonly left = computed(() => {
    const s = this.summary();
    if (!s) return '';
    const n = s.goals.calories - s.day.calories;
    return !s.day.calories ? 'Nothing logged yet today.' : n >= 0 ? `${whole(n)} kcal left of your goal.` : `${whole(-n)} kcal over your goal.`;
  });
  constructor() {
    const api = inject(Api), ui = inject(Ui);
    Promise.all([api.summary(isoDate(), 7), api.history({ size: 4 })]).then(([s, h]) => { this.meals.set(h.meals); this.summary.set(s); }, e => ui.fail(e));
  }
  protected names(m: Meal) { return m.items.map(i => i.food.name).join(', '); }
  protected when(m: Meal) { const d = niceDate(m.date); return `${capital(m.type)}, ${d === 'Today' || d === 'Yesterday' ? d.toLowerCase() : d}`; }
}
