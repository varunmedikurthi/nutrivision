import { Component, computed, input } from '@angular/core';
import { MACROS, whole } from '../../shared/format';
import { Nutrients } from '../../shared/types';

/** The day as a thali seen from above: one katori per nutrient, filled by area. */
@Component({
  selector: 'app-thali',
  host: { class: 'thali' },
  templateUrl: './thali.component.html',
  styleUrl: './thali.component.css',
})
export class ThaliComponent {
  readonly day = input.required<Nutrients>();
  readonly goals = input.required<Nutrients>();
  protected readonly total = computed(() => whole(this.day().calories));
  protected readonly goal = computed(() => whole(this.goals().calories));
  protected readonly bowls = computed(() => MACROS.map((m, i) => {
    const v = this.day()[m.key], g = this.goals()[m.key];
    return { ...m, x: i % 2 ? 318 : 122, y: i > 1 ? 318 : 122, r: 62 * Math.sqrt(Math.min(v / g, 1)), text: `${Math.round(v)} / ${g} g` };
  }));
  protected readonly label = computed(() => `${this.total()} of ${this.goal()} kcal. ` + this.bowls().map(b => `${b.name} ${b.text}`).join(', '));
}
