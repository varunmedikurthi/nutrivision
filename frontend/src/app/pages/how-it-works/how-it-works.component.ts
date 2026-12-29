import { Component, computed, inject, resource } from '@angular/core';
import { Api } from '../../services/api.service';
import { Percent1Pipe, WholePipe } from '../../shared/format';

@Component({
  selector: 'app-how',
  imports: [Percent1Pipe, WholePipe],
  templateUrl: './how-it-works.component.html',
  styleUrl: './how-it-works.component.css',
})
export class HowItWorksComponent {
  private readonly api = inject(Api);
  protected readonly about = resource({ loader: () => this.api.about().catch(() => undefined) });
  protected readonly scores = computed(() => {
    const r = this.about.value()?.report;
    return r ? [{ name: 'First guess correct', value: r.accuracy }, { name: 'Correct food in first five', value: r.top5_accuracy }, { name: 'First guess correct, Indian and added foods', value: r.groups.indian.accuracy },
      { name: 'First guess correct, Food-101 foods', value: r.groups.food101.accuracy }, { name: 'Precision (average over foods)', value: r.precision_macro }, { name: 'Recall (average over foods)', value: r.recall_macro }, { name: 'F1-score (average over foods)', value: r.f1_macro }] : [];
  });
}
