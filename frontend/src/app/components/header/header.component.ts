import { Component, computed, inject } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';
import { Session } from '../../services/api.service';

@Component({
  selector: 'app-header',
  imports: [RouterLink, RouterLinkActive],
  host: { '[class.in]': '!!user()', '[class.out]': '!user()' },
  templateUrl: './header.component.html',
  styleUrl: './header.component.css',
})
export class HeaderComponent {
  protected readonly user = inject(Session).user;
  protected readonly firstName = computed(() => this.user()?.name.split(' ')[0]);
  protected readonly links = [
    { path: '/dashboard', name: 'Today', icon: 'M4 11l8-7 8 7v9h-5v-6H9v6H4z' },
    { path: '/analyse', name: 'Analyse', icon: 'M4 8h4l2-3h4l2 3h4v11H4zM12 10a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z' },
    { path: '/history', name: 'History', icon: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 8v5l3 2' },
    { path: '/nutrition', name: 'Nutrition', icon: 'M5 20v-8M12 20V5M19 20v-11' }];
}
