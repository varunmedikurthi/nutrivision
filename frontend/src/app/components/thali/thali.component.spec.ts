import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { Api } from '../../services/api.service';
import { ThaliComponent } from './thali.component';

describe('ThaliComponent', () => {
  it('shows its content', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideRouter([]),
      { provide: Api, useValue: { about: async () => undefined, foods: async () => [], history: async () => ({ meals: [], page: 1, pages: 1, total: 0 }), summary: () => new Promise(() => {}) } }] });
    const fixture = TestBed.createComponent(ThaliComponent), text = () => fixture.nativeElement.textContent as string;
    fixture.componentRef.setInput('day', { calories: 500, protein: 10, carbohydrates: 20, fat: 5, fibre: 3 });
    fixture.componentRef.setInput('goals', { calories: 2000, protein: 60, carbohydrates: 275, fat: 65, fibre: 30 });
    await fixture.whenStable();
    expect(text()).toContain('500');
    expect(fixture.nativeElement.querySelectorAll('circle.fill').length).toBe(4);
  });
});
