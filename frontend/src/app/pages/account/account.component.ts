import { Component, computed, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { ApiError, Session } from '../../services/api.service';

@Component({
  selector: 'app-account',
  imports: [RouterLink],
  templateUrl: './account.component.html',
  styleUrl: './account.component.css',
})
export class AccountComponent {
  readonly mode = input.required<'login' | 'register'>();
  readonly next = input<string>();
  private readonly session = inject(Session);
  private readonly router = inject(Router);
  protected readonly isNew = computed(() => this.mode() === 'register');
  protected readonly errors = signal<Record<string, string>>({});
  protected readonly problem = signal('');
  protected readonly busy = signal(false);
  protected readonly inputs = computed(() => [
    ...(this.isNew() ? [{ name: 'name', label: 'Name', type: 'text', auto: 'name', hint: '' }] : []),
    { name: 'email', label: 'Email', type: 'email', auto: 'email', hint: '' },
    { name: 'password', label: 'Password', type: 'password', auto: this.isNew() ? 'new-password' : 'current-password', hint: this.isNew() ? 'At least 8 characters, with a letter and a number.' : '' }]);

  protected async submit(e: Event, form: HTMLFormElement) {
    e.preventDefault();
    this.errors.set({}); this.problem.set(''); this.busy.set(true);
    try {
      await this.session.enter(this.mode(), Object.fromEntries(new FormData(form)));
      const next = this.next() ?? '';
      await this.router.navigateByUrl(/^\/[a-z]/.test(next) ? next : '/dashboard'); // only addresses on this site
    } catch (err) {
      const x = err as ApiError;
      this.errors.set(x.fields ?? {});
      if (!x.hasFields) this.problem.set(x.message);
      form.querySelector<HTMLInputElement>('#' + (Object.keys(x.fields ?? {})[0] ?? 'email'))?.focus();
    } finally { this.busy.set(false); }
  }
}
