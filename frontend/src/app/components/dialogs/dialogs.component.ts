import { Component, computed, inject, signal } from '@angular/core';
import { WholePipe } from '../../shared/format';
import { Food } from '../../shared/types';
import { Modal } from '../../shared/modal.directive';
import { Ui } from '../../services/ui.service';

@Component({
  selector: 'app-dialogs',
  imports: [Modal, WholePipe],
  templateUrl: './dialogs.component.html',
  styleUrl: './dialogs.component.css',
})
export class DialogsComponent {
  protected readonly ui = inject(Ui);
  protected readonly query = signal('');
  protected readonly hits = computed(() => {
    const words = this.query().toLowerCase().split(/\s+/).filter(Boolean);
    return (this.ui.picker()?.foods ?? []).filter(f => words.every(w => f.name.toLowerCase().includes(w)));
  });
  protected choose(f: Food | null) { this.query.set(''); this.ui.picker()?.done(f); }
}
