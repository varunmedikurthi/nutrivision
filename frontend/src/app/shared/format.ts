import { Pipe, PipeTransform } from '@angular/core';
import { Nutrient } from './types';

export const MACROS: { key: Exclude<Nutrient, 'calories'>; name: string; long: string; color: string }[] = [
  { key: 'protein', name: 'Protein', long: 'Protein', color: '#df7459' }, { key: 'carbohydrates', name: 'Carbs', long: 'Carbohydrates', color: '#f0b429' },
  { key: 'fat', name: 'Fat', long: 'Fat', color: '#ab92d0' }, { key: 'fibre', name: 'Fibre', long: 'Fibre', color: '#7fb56d' }];
export const MEALS = ['breakfast', 'lunch', 'snack', 'dinner'] as const;

export const whole = (n: number) => Math.round(n).toLocaleString('en-IN');
export const grams = (n: number) => (n < 10 ? Math.round(n * 10) / 10 : Math.round(n)) + ' g';
export const isoDate = (d = new Date()) => new Date(d.getTime() - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
export const niceDate = (iso: string) => iso === isoDate() ? 'Today' : iso === isoDate(new Date(Date.now() - 864e5)) ? 'Yesterday'
  : new Date(iso + 'T00:00').toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' });
export const capital = (t: string) => t[0].toUpperCase() + t.slice(1);

@Pipe({ name: 'whole' }) export class WholePipe implements PipeTransform { transform = whole; }
@Pipe({ name: 'grams' }) export class GramsPipe implements PipeTransform { transform = grams; }
@Pipe({ name: 'niceDate' }) export class NiceDatePipe implements PipeTransform { transform = niceDate; }
@Pipe({ name: 'capital' }) export class CapitalPipe implements PipeTransform { transform = capital; }
@Pipe({ name: 'percent1' }) export class Percent1Pipe implements PipeTransform { transform = (v: number) => (v * 100).toFixed(1) + '%'; }
