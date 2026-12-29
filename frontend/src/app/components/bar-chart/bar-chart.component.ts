import { Component, DestroyRef, ElementRef, effect, inject, input, viewChild } from '@angular/core';
import { BarController, BarElement, CategoryScale, Chart, ChartDataset, Legend, LinearScale, LineController, LineElement, PointElement, Tooltip } from 'chart.js';
import { MACROS } from '../../shared/format';
import { Summary } from '../../shared/types';

Chart.register(BarController, BarElement, LineController, LineElement, PointElement, CategoryScale, LinearScale, Legend, Tooltip);
Chart.defaults.font.family = 'Mukta, sans-serif';
Chart.defaults.font.size = 14;
Chart.defaults.color = '#56656b';
Chart.defaults.maintainAspectRatio = false;
Chart.defaults.plugins.tooltip.backgroundColor = '#2a1736';
Chart.defaults.plugins.tooltip.padding = 10;
if (matchMedia('(prefers-reduced-motion: reduce)').matches) Chart.defaults.animation = false;

export type Series = ChartDataset<'bar' | 'line', number[]>;
const day = (iso: string) => new Date(iso + 'T00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
export const dayLabels = (s: Summary) => s.days.map(d => day(d.date));
export const calorieBar = (data: number[], label = 'Calories'): Series => ({ type: 'bar', label, data, pointStyle: 'rectRounded', backgroundColor: '#4a2263', borderRadius: 5, maxBarThickness: 48, order: 2 });
export const calorieSeries = (s: Summary): Series[] => [calorieBar(s.days.map(d => d.calories)),
  { type: 'line', label: 'Goal', pointStyle: 'line', data: s.days.map(() => s.goals.calories), borderColor: '#c98a00', borderDash: [6, 5], borderWidth: 2, pointRadius: 0, pointHitRadius: 0, order: 1 }];
export const macroSeries = (s: Summary): Series[] => MACROS.map(m => ({ type: 'bar', label: m.name, pointStyle: 'rectRounded', data: s.days.map(d => d[m.key]), backgroundColor: m.color, borderColor: '#fff', borderWidth: { top: 2, right: 0, bottom: 0, left: 0 }, maxBarThickness: 48 }));

@Component({ selector: 'app-bar-chart', host: { class: 'chart' }, templateUrl: './bar-chart.component.html',
  styleUrl: './bar-chart.component.css', })
export class BarChartComponent {
  readonly label = input.required<string>();
  readonly names = input.required<string[]>();
  readonly series = input.required<Series[]>();
  readonly unit = input('kcal');
  readonly stacked = input(false);
  private readonly canvas = viewChild.required<ElementRef<HTMLCanvasElement>>('canvas');
  private chart?: Chart<'bar' | 'line', number[], string>;

  constructor() {
    effect(() => {
      const stacked = this.stacked(), series = this.series();
      this.chart?.destroy();
      this.chart = new Chart<'bar' | 'line', number[], string>(this.canvas().nativeElement, {
        type: 'bar', data: { labels: this.names(), datasets: series },
        options: {
          interaction: { mode: 'index', intersect: false },
          scales: {
            x: { stacked, grid: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 12 } },
            y: { stacked, beginAtZero: true, border: { display: false }, grid: { color: '#dfe7ea' }, ticks: { maxTicksLimit: 6 }, title: { display: true, text: this.unit() } },
          },
          plugins: { legend: { display: series.length > 1, position: 'bottom', labels: { usePointStyle: true, pointStyleWidth: 22 } } },
        },
      });
    });
    inject(DestroyRef).onDestroy(() => this.chart?.destroy());
  }
}
