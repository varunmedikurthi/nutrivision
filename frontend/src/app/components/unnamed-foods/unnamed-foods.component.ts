import { Component, input, output } from '@angular/core';
import { Finding, Food } from '../../shared/types';

export interface Unnamed { id: number; number: number; finding: Finding; }

/** Places on the photo that look like food but could not be named with confidence. */
@Component({
  selector: 'app-unnamed-foods',
  templateUrl: './unnamed-foods.component.html',
  styleUrl: './unnamed-foods.component.css',
})
export class UnnamedFoodsComponent {
  readonly foods = input.required<Unnamed[]>();
  readonly picked = output<{ place: Unnamed; food: Food }>();
  readonly search = output<Unnamed>();
  readonly skipped = output<Unnamed>();
  protected guesses(u: Unnamed) { return [u.finding.food, ...u.finding.alternatives.map(a => a.food)].slice(0, 4); }
}
