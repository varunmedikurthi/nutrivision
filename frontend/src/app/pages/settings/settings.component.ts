import { Component, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { ApiError, Session } from '../../services/api.service';
import { Ui } from '../../services/ui.service';
import { GoalKey, User } from '../../shared/types';

@Component({
  selector: 'app-settings',
  templateUrl: './settings.component.html',
  styleUrl: './settings.component.css',
})
export class SettingsComponent {
  protected readonly session = inject(Session);
  private readonly ui = inject(Ui);
  private readonly router = inject(Router);
  protected readonly errors = signal<Record<string, string>>({});
  protected readonly goals: { key: GoalKey; label: string }[] = [{ key: 'calorie_goal', label: 'Calories (kcal)' }, { key: 'protein_goal', label: 'Protein (g)' }, { key: 'carbohydrate_goal', label: 'Carbohydrates (g)' }, { key: 'fat_goal', label: 'Fat (g)' }, { key: 'fibre_goal', label: 'Fibre (g)' }];

  protected async save(e: Event, form: HTMLFormElement) {
    e.preventDefault(); this.errors.set({});
    const data = new FormData(form), change: Partial<User> = { name: String(data.get('name')) };
    for (const g of this.goals) change[g.key] = Number(data.get(g.key));
    try { await this.session.update(change); this.ui.toast('Changes saved'); } catch (x) { this.show(x); }
  }
  protected async logout() { try { await this.session.leave(); await this.router.navigateByUrl('/'); } catch (x) { this.ui.fail(x); } }
  protected async remove(e: Event, password: string) {
    e.preventDefault(); this.errors.set({});
    if (!password) return this.errors.set({ password: 'Enter your password to delete the account.' });
    if (!await this.ui.ask({ title: 'Delete your account?', text: 'All your meals and photos will be removed. This cannot be undone.', action: 'Delete account' })) return;
    try { await this.session.remove(password); await this.router.navigateByUrl('/'); } catch (x) { this.show(x); }
  }
  private show(x: unknown) { this.errors.set((x as ApiError).fields ?? {}); this.ui.fail(x); }
}
