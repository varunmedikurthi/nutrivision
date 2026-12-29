import { Component, inject } from '@angular/core';
import { Ui } from '../../services/ui.service';

@Component({
  selector: 'app-toast',
  templateUrl: './toast.component.html',
  styleUrl: './toast.component.css',
})
export class ToastComponent {
  protected readonly ui = inject(Ui);
}
