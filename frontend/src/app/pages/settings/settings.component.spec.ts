import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { Api, Session } from '../../services/api.service';
import { SettingsComponent } from './settings.component';

describe('SettingsComponent', () => {
  it('shows its content', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideRouter([]),
      { provide: Api, useValue: { about: async () => undefined, foods: async () => [], history: async () => ({ meals: [], page: 1, pages: 1, total: 0 }), summary: () => new Promise(() => {}) } }] });
    const fixture = TestBed.createComponent(SettingsComponent), text = () => fixture.nativeElement.textContent as string;
    TestBed.inject(Session).user.set({ name: 'Asha', email: 'asha@example.com', calorie_goal: 2000, protein_goal: 60, carbohydrate_goal: 275, fat_goal: 65, fibre_goal: 30 });
    await fixture.whenStable();
    expect(text()).toContain('Daily goals');
  });
});
