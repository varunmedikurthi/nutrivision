import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Session } from '../../services/api.service';

@Component({
  selector: 'app-footer',
  imports: [RouterLink],
  host: { '[class.in]': '!!user()', '[class.out]': '!user()' },
  templateUrl: './footer.component.html',
  styleUrl: './footer.component.css',
})
export class FooterComponent {
  protected readonly user = inject(Session).user;
}
