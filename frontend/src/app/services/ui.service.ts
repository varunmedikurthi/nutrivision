import { Injectable, inject, signal } from '@angular/core';
import { Api } from './api.service';
import { Food, MealItem } from '../shared/types';

export interface Question { title: string; text: string; action: string; }
/** Toast messages and dialogs, used by every page. */
@Injectable({ providedIn: 'root' })
export class Ui {
  readonly message = signal<{ text: string; bad: boolean } | null>(null);
  readonly picker = signal<{ title: string; foods: Food[]; done: (f: Food | null) => void } | null>(null);
  readonly question = signal<(Question & { done: (yes: boolean) => void }) | null>(null);
  private readonly api = inject(Api);
  private timer?: ReturnType<typeof setTimeout>;

  toast(text: string, bad = false) {
    clearTimeout(this.timer);
    this.message.set({ text, bad });
    this.timer = setTimeout(() => this.message.set(null), bad ? 6000 : 3500);
  }
  fail(e: unknown) { this.toast(e instanceof Error ? e.message : 'Something went wrong. Try again.', true); }

  /** Search dialog over the nutrition table. Gives the chosen food, or null when closed. */
  async pickFood(title = 'Choose a food'): Promise<Food | null> {
    let foods: Food[];
    try { foods = await this.api.foods(); } catch (e) { this.fail(e); return null; }
    return new Promise(done => this.picker.set({ title, foods, done: f => { this.picker.set(null); done(f); } }));
  }
  ask(q: Question): Promise<boolean> { return new Promise(done => this.question.set({ ...q, done: yes => { this.question.set(null); done(yes); } })); }
}
