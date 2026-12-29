import { HttpClient, HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, firstValueFrom, throwError } from 'rxjs';
import { About, Analysis, Box, Finding, Food, History, Meal, MealType, Summary, User } from '../shared/types';

/** An error with a message that is ready to show, plus messages for single form fields. */
export class ApiError extends Error {
  constructor(message: string, readonly status: number, readonly fields: Record<string, string> = {}) { super(message); }
  get hasFields() { return Object.keys(this.fields).length > 0; }
}

export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const session = inject(Session), router = inject(Router);
  return next(req).pipe(catchError((e: HttpErrorResponse) => {
    if (e.status === 401 && !req.url.endsWith('/login')) {
      session.user.set(null);
      void router.navigate(['/login'], { queryParams: { next: router.url } });
    }
    const body = e.error as { error?: string; fields?: Record<string, string> } | null;
    const text = e.status === 0 ? 'Could not reach the server. Check that it is running, then try again.' : body?.error ?? 'Something went wrong. Try again.';
    return throwError(() => new ApiError(text, e.status, body?.fields));
  }));
};

/** Who is logged in. */
@Injectable({ providedIn: 'root' })
export class Session {
  readonly user = signal<User | null>(null);
  private readonly http = inject(HttpClient);
  private loaded?: Promise<void>;

  /** Ask the server once; later calls reuse the answer. */
  ready() {
    return this.loaded ??= firstValueFrom(this.http.get<{ user: User | null }>('/api/session')).then(r => this.user.set(r.user), () => { this.loaded = undefined; });
  }
  async enter(mode: 'login' | 'register', data: object) { this.user.set((await firstValueFrom(this.http.post<{ user: User }>('/api/' + mode, data))).user); }
  async leave() { await firstValueFrom(this.http.post('/api/logout', {})); this.user.set(null); }
  async update(data: Partial<User>) { this.user.set((await firstValueFrom(this.http.patch<{ user: User }>('/api/me', data))).user); }
  async remove(password: string) { await firstValueFrom(this.http.delete('/api/me', { body: { password } })); this.user.set(null); }
}

export const loggedIn: CanActivateFn = async (_, state) => {
  const session = inject(Session), router = inject(Router);
  await session.ready();
  return session.user() ? true : router.createUrlTree(['/login'], { queryParams: { next: state.url } });
};
export const loggedOut: CanActivateFn = async () => {
  const session = inject(Session), router = inject(Router);
  await session.ready();
  return session.user() ? router.createUrlTree(['/dashboard']) : true;
};

export interface MealToSave { analysis: string | null; type: MealType; date: string; items: { food_id: number; weight: number; weight_source: string; proof?: string }[]; }

/** One method for each address of the REST API. */
@Injectable({ providedIn: 'root' })
export class Api {
  private readonly http = inject(HttpClient);
  private foodList?: Promise<Food[]>;

  about() { return firstValueFrom(this.http.get<About>('/api/about')); }
  foods() {
    return this.foodList ??= firstValueFrom(this.http.get<{ foods: Food[] }>('/api/foods')).then(r => r.foods, e => { this.foodList = undefined; throw e; });
  }
  analyse(file: File) {
    const form = new FormData();
    form.append('image', file, file.name);
    return firstValueFrom(this.http.post<Analysis>('/api/analyze-food', form));
  }
  region(analysis: string, box: Box) { return firstValueFrom(this.http.post<{ state: Finding['state']; item: Finding }>('/api/analyze-region', { analysis, box })); }
  portion(body: object) { return firstValueFrom(this.http.post<{ items: { weight: number; low: number; high: number }[] }>('/api/estimate-portion', body)); }
  saveMeal(meal: MealToSave) { return firstValueFrom(this.http.post<{ meal: Meal }>('/api/meals', meal)); }
  history(params: Record<string, string | number>) { return firstValueFrom(this.http.get<History>('/api/meal-history', { params })); }
  changeItem(id: number, change: { food_id?: number; weight?: number }) { return firstValueFrom(this.http.put<{ meal: Meal }>('/api/meal-items/' + id, change)); }
  deleteMeal(id: number) { return firstValueFrom(this.http.delete('/api/meals/' + id)); }
  summary(date: string, days: number) { return firstValueFrom(this.http.get<Summary>('/api/nutrition-summary', { params: { date, days } })); }
}
