import { Component, inject, resource, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Api } from '../../services/api.service';
import { Percent1Pipe, WholePipe } from '../../shared/format';

interface Shape { x: number; y: number; r: number; turn: number; color: string; }
/** Repeatable random numbers, so the drawing looks the same on every visit. */
function scatter(seed: number) {
  const next = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  return { next, spot: (r: number, max: number) => { const a = next() * 6.283, d = Math.sqrt(next()) * (max - r); return { x: Math.cos(a) * d, y: Math.sin(a) * d }; } };
}
function bits(seed: number, count: number, size: number, max: number, colors: string[]): Shape[] {
  const s = scatter(seed);
  return Array.from({ length: count }, (_, i) => ({ ...s.spot(size + 2, max), r: size * (.6 + s.next() * .6), turn: s.next() * 180, color: colors[i % colors.length] }));
}

@Component({
  selector: 'app-home',
  imports: [RouterLink, WholePipe, Percent1Pipe],
  templateUrl: './home.component.html',
  styleUrl: './home.component.css',
})
export class HomeComponent {
  private readonly api = inject(Api);
  protected readonly about = resource({ loader: () => this.api.about().catch(() => undefined) });
  protected readonly active = signal('');
  protected readonly rice = bits(7, 120, 6, 64, ['#e6dcc0', '#f3ecd8', '#f3ecd8']);
  protected readonly bowls = [
    { key: 'dal_tadka', x: 122, y: 122, fill: '#e7a227', bits: bits(11, 24, 3, 52, ['#c97f14', '#c97f14', '#c97f14', '#5a8a3a']) },
    { key: 'palak_paneer', x: 318, y: 122, fill: '#4f7d3c', bits: bits(29, 7, 13, 54, ['#fbf3dc']) },
    { key: 'raita', x: 122, y: 318, fill: '#faf6ea', bits: bits(17, 24, 3, 52, ['#df7459', '#9cc07a', '#9cc07a']) },
    { key: 'gulab_jamun', x: 318, y: 318, fill: '#f3d9a4', bits: [
      { x: -19, y: -10, r: 22, turn: 0, color: '#7c3a1c' }, { x: -26, y: -18, r: 5, turn: 0, color: '#a55a30' }, { x: 20, y: 12, r: 22, turn: 0, color: '#7c3a1c' }, { x: 13, y: 4, r: 5, turn: 0, color: '#a55a30' }] },
  ];
  protected total(plate: { calories: number }[]) { return plate.reduce((a, p) => a + p.calories, 0); }
}
